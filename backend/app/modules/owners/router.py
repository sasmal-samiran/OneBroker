from datetime import datetime
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.config import get_settings
from app.database.connection import get_db
from app.database.models import Enquiry, OwnerDocument, Profile, Property, PropertyImage
from app.modules.authentication.deps import require_roles
from app.modules.properties.schemas import (
    PaginatedPropertiesResponse,
    PropertyAvailabilityUpdateRequest,
    PropertyCreateRequest,
    PropertyDetailResponse,
    PropertyImageResponse,
    PropertyUpdateRequest,
)
from app.modules.properties.service import (
    paginate_properties,
    property_load_options,
    resolve_amenities,
    serialize_property_detail,
    validate_location_id,
)
from app.services.storage import (
    MAX_DOC_BYTES,
    MAX_IMAGE_BYTES,
    create_signed_document_url,
    delete_object,
    upload_owner_document,
    upload_property_image,
)
from app.utils.slug import build_unique_slug

router = APIRouter(
    prefix="/owners",
    tags=["owners"],
    dependencies=[Depends(require_roles("owner", "admin"))],
)

EnquiryStatus = Literal["new", "contacted", "scheduled", "closed"]

MODERATION_TRIGGER_FIELDS = {
    "name",
    "category",
    "description",
    "address",
    "locality",
    "city",
    "state",
    "landmark",
    "room_type",
    "gender_preference",
    "food_availability",
    "rules",
}


class OwnerEnquiryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    property_id: UUID
    property_name: str
    property_slug: str
    customer_id: UUID
    message: str
    contact_name: str
    contact_phone: str
    contact_email: str | None
    status: str
    owner_notes: str | None
    created_at: datetime
    updated_at: datetime


class EnquiryStatusUpdateRequest(BaseModel):
    status: EnquiryStatus
    owner_notes: str | None = Field(default=None, max_length=2000)


def _get_owned_property(db: Session, property_id: UUID, profile: Profile) -> Property:
    prop = db.scalar(
        select(Property).options(*property_load_options()).where(Property.id == property_id)
    )
    if not prop:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Property not found.")
    if profile.role != "admin" and prop.owner_id != profile.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only manage your own properties.",
        )
    return prop


@router.get("/properties", response_model=PaginatedPropertiesResponse)
def list_my_properties(
    status_filter: str | None = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=50),
    profile: Profile = Depends(require_roles("owner", "admin")),
    db: Session = Depends(get_db),
) -> PaginatedPropertiesResponse:
    filters = [Property.owner_id == profile.id]
    if status_filter:
        filters.append(Property.verification_status == status_filter)
    total = db.scalar(select(func.count(Property.id)).where(*filters)) or 0
    stmt = select(Property).where(*filters).order_by(Property.updated_at.desc())
    return paginate_properties(db, stmt, total, page, page_size)


@router.post("/properties", response_model=PropertyDetailResponse, status_code=status.HTTP_201_CREATED)
def create_property(
    payload: PropertyCreateRequest,
    profile: Profile = Depends(require_roles("owner", "admin")),
    db: Session = Depends(get_db),
) -> PropertyDetailResponse:
    validate_location_id(db, payload.location_id)
    amenities = resolve_amenities(db, payload.amenity_slugs)

    prop = Property(
        owner_id=profile.id,
        location_id=payload.location_id,
        name=payload.name.strip(),
        slug=build_unique_slug(payload.name, payload.locality, payload.city),
        category=payload.category,
        description=payload.description.strip() if payload.description else None,
        address=payload.address.strip(),
        locality=payload.locality.strip(),
        city=payload.city.strip(),
        state=payload.state.strip(),
        pincode=payload.pincode.strip() if payload.pincode else None,
        landmark=payload.landmark.strip() if payload.landmark else None,
        monthly_rent=payload.monthly_rent,
        security_deposit=payload.security_deposit,
        room_type=payload.room_type,
        gender_preference=payload.gender_preference,
        food_availability=payload.food_availability,
        rules=payload.rules.strip() if payload.rules else None,
        available_beds=payload.available_beds,
        is_available=payload.available_beds > 0,
        is_featured=False,
        verification_status="pending",
    )
    prop.amenities = amenities
    db.add(prop)
    db.commit()

    created = _get_owned_property(db, prop.id, profile)
    return serialize_property_detail(created, include_moderation_notes=True)


@router.patch("/properties/{property_id}", response_model=PropertyDetailResponse)
def update_property(
    property_id: UUID,
    payload: PropertyUpdateRequest,
    profile: Profile = Depends(require_roles("owner", "admin")),
    db: Session = Depends(get_db),
) -> PropertyDetailResponse:
    prop = _get_owned_property(db, property_id, profile)
    updates = payload.model_dump(exclude_unset=True)

    if "location_id" in updates:
        validate_location_id(db, updates["location_id"])

    amenity_slugs = updates.pop("amenity_slugs", None)
    if amenity_slugs is not None:
        prop.amenities = resolve_amenities(db, amenity_slugs)

    needs_re_review = False
    for field, value in updates.items():
        cleaned = value.strip() if isinstance(value, str) else value
        if getattr(prop, field) != cleaned:
            setattr(prop, field, cleaned)
            if field in MODERATION_TRIGGER_FIELDS:
                needs_re_review = True

    if needs_re_review and profile.role != "admin" and prop.verification_status == "approved":
        prop.verification_status = "pending"
        prop.rejection_reason = None

    db.commit()
    refreshed = _get_owned_property(db, prop.id, profile)
    return serialize_property_detail(refreshed, include_moderation_notes=True)


@router.patch("/properties/{property_id}/availability", response_model=PropertyDetailResponse)
def update_property_availability(
    property_id: UUID,
    payload: PropertyAvailabilityUpdateRequest,
    profile: Profile = Depends(require_roles("owner", "admin")),
    db: Session = Depends(get_db),
) -> PropertyDetailResponse:
    prop = _get_owned_property(db, property_id, profile)
    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(prop, field, value)
    if "available_beds" in updates and "is_available" not in updates:
        prop.is_available = updates["available_beds"] > 0
    db.commit()
    refreshed = _get_owned_property(db, prop.id, profile)
    return serialize_property_detail(refreshed, include_moderation_notes=True)


@router.delete("/properties/{property_id}", status_code=status.HTTP_200_OK)
def archive_property(
    property_id: UUID,
    profile: Profile = Depends(require_roles("owner", "admin")),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    """Soft-remove a listing by archiving it while preserving enquiry history."""
    prop = _get_owned_property(db, property_id, profile)
    prop.verification_status = "archived"
    prop.is_available = False
    prop.is_featured = False
    db.commit()
    return {"status": "archived", "id": str(prop.id)}


@router.get("/enquiries", response_model=list[OwnerEnquiryResponse])
def list_owner_enquiries(
    status_filter: EnquiryStatus | None = Query(default=None, alias="status"),
    profile: Profile = Depends(require_roles("owner", "admin")),
    db: Session = Depends(get_db),
) -> list[OwnerEnquiryResponse]:
    stmt = (
        select(Enquiry)
        .options(selectinload(Enquiry.property))
        .where(Enquiry.owner_id == profile.id)
        .order_by(Enquiry.created_at.desc())
    )
    if status_filter:
        stmt = stmt.where(Enquiry.status == status_filter)
    rows = db.scalars(stmt).all()
    return [
        OwnerEnquiryResponse(
            id=e.id,
            property_id=e.property_id,
            property_name=e.property.name,
            property_slug=e.property.slug,
            customer_id=e.customer_id,
            message=e.message,
            contact_name=e.contact_name,
            contact_phone=e.contact_phone,
            contact_email=e.contact_email,
            status=e.status,
            owner_notes=e.owner_notes,
            created_at=e.created_at,
            updated_at=e.updated_at,
        )
        for e in rows
    ]


@router.patch("/enquiries/{enquiry_id}", response_model=OwnerEnquiryResponse)
def update_enquiry_status(
    enquiry_id: UUID,
    payload: EnquiryStatusUpdateRequest,
    profile: Profile = Depends(require_roles("owner", "admin")),
    db: Session = Depends(get_db),
) -> OwnerEnquiryResponse:
    enquiry = db.scalar(
        select(Enquiry).options(selectinload(Enquiry.property)).where(Enquiry.id == enquiry_id)
    )
    if not enquiry:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Enquiry not found.")
    if profile.role != "admin" and enquiry.owner_id != profile.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only update enquiries for your own properties.",
        )

    enquiry.status = payload.status
    if payload.owner_notes is not None:
        enquiry.owner_notes = payload.owner_notes.strip() or None
    db.commit()
    db.refresh(enquiry)
    return OwnerEnquiryResponse(
        id=enquiry.id,
        property_id=enquiry.property_id,
        property_name=enquiry.property.name,
        property_slug=enquiry.property.slug,
        customer_id=enquiry.customer_id,
        message=enquiry.message,
        contact_name=enquiry.contact_name,
        contact_phone=enquiry.contact_phone,
        contact_email=enquiry.contact_email,
        status=enquiry.status,
        owner_notes=enquiry.owner_notes,
        created_at=enquiry.created_at,
        updated_at=enquiry.updated_at,
    )


MAX_IMAGES_PER_PROPERTY = 10


class OwnerDocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    owner_id: UUID
    document_type: str
    status: str
    notes: str | None
    created_at: datetime
    updated_at: datetime


@router.post(
    "/properties/{property_id}/images",
    response_model=PropertyImageResponse,
    status_code=status.HTTP_201_CREATED,
)
async def add_property_image(
    property_id: UUID,
    file: UploadFile = File(...),
    alt_text: str | None = Form(default=None, max_length=200),
    is_primary: bool = Form(default=False),
    profile: Profile = Depends(require_roles("owner", "admin")),
    db: Session = Depends(get_db),
) -> PropertyImage:
    prop = _get_owned_property(db, property_id, profile)
    if len(prop.images) >= MAX_IMAGES_PER_PROPERTY:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Maximum {MAX_IMAGES_PER_PROPERTY} images allowed per property.",
        )

    content = await file.read(MAX_IMAGE_BYTES + 1)
    object_key, public_url = upload_property_image(str(prop.id), content, file.content_type)

    should_be_primary = is_primary or len(prop.images) == 0
    if should_be_primary:
        for existing in prop.images:
            existing.is_primary = False

    next_order = max((img.sort_order for img in prop.images), default=-1) + 1
    image = PropertyImage(
        property_id=prop.id,
        object_key=object_key,
        url=public_url,
        alt_text=alt_text.strip() if alt_text else prop.name[:200],
        is_primary=should_be_primary,
        sort_order=next_order,
    )
    db.add(image)
    db.commit()
    db.refresh(image)
    return image


@router.patch(
    "/properties/{property_id}/images/{image_id}/primary",
    response_model=PropertyImageResponse,
)
def set_primary_property_image(
    property_id: UUID,
    image_id: UUID,
    profile: Profile = Depends(require_roles("owner", "admin")),
    db: Session = Depends(get_db),
) -> PropertyImage:
    prop = _get_owned_property(db, property_id, profile)
    target = next((img for img in prop.images if img.id == image_id), None)
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Image not found.")
    for img in prop.images:
        img.is_primary = img.id == image_id
    db.commit()
    db.refresh(target)
    return target


@router.delete(
    "/properties/{property_id}/images/{image_id}",
    status_code=status.HTTP_200_OK,
)
def remove_property_image(
    property_id: UUID,
    image_id: UUID,
    profile: Profile = Depends(require_roles("owner", "admin")),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    prop = _get_owned_property(db, property_id, profile)
    target = next((img for img in prop.images if img.id == image_id), None)
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Image not found.")

    settings = get_settings()
    delete_object(settings.supabase_public_bucket, target.object_key)
    was_primary = target.is_primary
    db.delete(target)
    db.flush()

    if was_primary:
        remaining = [img for img in prop.images if img.id != image_id]
        if remaining:
            remaining[0].is_primary = True
    db.commit()
    return {"status": "deleted", "id": str(image_id)}


@router.post(
    "/documents",
    response_model=OwnerDocumentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_verification_document(
    document_type: str = Form(..., min_length=2, max_length=60),
    file: UploadFile = File(...),
    profile: Profile = Depends(require_roles("owner", "admin")),
    db: Session = Depends(get_db),
) -> OwnerDocument:
    content = await file.read(MAX_DOC_BYTES + 1)
    object_key = upload_owner_document(str(profile.id), content, file.content_type)
    doc = OwnerDocument(
        owner_id=profile.id,
        document_type=document_type.strip().lower(),
        object_key=object_key,
        status="pending",
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return doc


@router.get("/documents", response_model=list[OwnerDocumentResponse])
def list_my_documents(
    profile: Profile = Depends(require_roles("owner", "admin")),
    db: Session = Depends(get_db),
) -> list[OwnerDocument]:
    return list(
        db.scalars(
            select(OwnerDocument)
            .where(OwnerDocument.owner_id == profile.id)
            .order_by(OwnerDocument.created_at.desc())
        ).all()
    )


@router.get("/documents/{document_id}/url")
def get_my_document_signed_url(
    document_id: UUID,
    profile: Profile = Depends(require_roles("owner", "admin")),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    doc = db.get(OwnerDocument, document_id)
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    if profile.role != "admin" and doc.owner_id != profile.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only access your own verification documents.",
        )
    return {"signed_url": create_signed_document_url(doc.object_key, expires_in=300)}
