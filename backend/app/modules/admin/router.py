from datetime import datetime, timezone
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.database.connection import get_db
from app.database.models import Enquiry, OwnerDocument, Profile, Property
from app.modules.authentication.deps import require_roles
from app.modules.authentication.router import ProfileResponse
from app.modules.enquiries.router import EnquiryResponse, _serialize_enquiry
from app.modules.owners.router import OwnerDocumentResponse
from app.modules.properties.schemas import (
    PaginatedPropertiesResponse,
    PropertyDetailResponse,
    VerificationStatus,
)
from app.modules.properties.service import (
    paginate_properties,
    property_load_options,
    serialize_property_detail,
)
from app.services.storage import create_signed_document_url

router = APIRouter(
    prefix="/admin",
    tags=["admin"],
    dependencies=[Depends(require_roles("admin"))],
)


class AdminStatsResponse(BaseModel):
    total_properties: int
    pending_properties: int
    approved_properties: int
    rejected_properties: int
    total_owners: int
    total_customers: int
    total_enquiries: int
    new_enquiries: int


class PropertyModerationRequest(BaseModel):
    action: Literal["approve", "reject", "archive"]
    rejection_reason: str | None = Field(default=None, max_length=1000)
    is_featured: bool | None = None


class AdminUserUpdateRequest(BaseModel):
    is_active: bool | None = None
    is_verified_owner: bool | None = None


@router.get("/stats", response_model=AdminStatsResponse)
def get_dashboard_stats(db: Session = Depends(get_db)) -> AdminStatsResponse:
    def _count(stmt) -> int:
        return db.scalar(stmt) or 0

    return AdminStatsResponse(
        total_properties=_count(select(func.count(Property.id))),
        pending_properties=_count(
            select(func.count(Property.id)).where(Property.verification_status == "pending")
        ),
        approved_properties=_count(
            select(func.count(Property.id)).where(Property.verification_status == "approved")
        ),
        rejected_properties=_count(
            select(func.count(Property.id)).where(Property.verification_status == "rejected")
        ),
        total_owners=_count(select(func.count(Profile.id)).where(Profile.role == "owner")),
        total_customers=_count(select(func.count(Profile.id)).where(Profile.role == "customer")),
        total_enquiries=_count(select(func.count(Enquiry.id))),
        new_enquiries=_count(select(func.count(Enquiry.id)).where(Enquiry.status == "new")),
    )


@router.get("/properties", response_model=PaginatedPropertiesResponse)
def list_all_properties(
    status_filter: VerificationStatus | None = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=50),
    db: Session = Depends(get_db),
) -> PaginatedPropertiesResponse:
    filters = []
    if status_filter:
        filters.append(Property.verification_status == status_filter)
    total = db.scalar(select(func.count(Property.id)).where(*filters)) or 0
    stmt = select(Property).where(*filters).order_by(Property.created_at.desc())
    return paginate_properties(db, stmt, total, page, page_size)


@router.patch("/properties/{property_id}/moderate", response_model=PropertyDetailResponse)
def moderate_property(
    property_id: UUID,
    payload: PropertyModerationRequest,
    admin: Profile = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> PropertyDetailResponse:
    prop = db.scalar(
        select(Property).options(*property_load_options()).where(Property.id == property_id)
    )
    if not prop:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Property not found.")

    if payload.action == "approve":
        prop.verification_status = "approved"
        prop.rejection_reason = None
        if payload.is_featured is not None:
            prop.is_featured = payload.is_featured
    elif payload.action == "reject":
        if not payload.rejection_reason or not payload.rejection_reason.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Rejection reason is required when rejecting a property.",
            )
        prop.verification_status = "rejected"
        prop.rejection_reason = payload.rejection_reason.strip()
        prop.is_featured = False
    elif payload.action == "archive":
        prop.verification_status = "archived"
        prop.is_available = False
        prop.is_featured = False

    prop.reviewed_by = admin.id
    prop.reviewed_at = datetime.now(timezone.utc)
    db.commit()

    refreshed = db.scalar(
        select(Property).options(*property_load_options()).where(Property.id == property_id)
    )
    return serialize_property_detail(refreshed, include_moderation_notes=True)


@router.get("/users", response_model=list[ProfileResponse])
def list_users(
    role: Literal["customer", "owner", "admin"] | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> list[Profile]:
    stmt = select(Profile).order_by(Profile.created_at.desc()).offset(offset).limit(limit)
    if role:
        stmt = stmt.where(Profile.role == role)
    return list(db.scalars(stmt).all())


@router.patch("/users/{user_id}", response_model=ProfileResponse)
def update_user_status(
    user_id: UUID,
    payload: AdminUserUpdateRequest,
    admin: Profile = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> Profile:
    user = db.get(Profile, user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    if user.id == admin.id and payload.is_active is False:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot deactivate your own admin account.",
        )
    if payload.is_active is not None:
        user.is_active = payload.is_active
    if payload.is_verified_owner is not None:
        user.is_verified_owner = payload.is_verified_owner
    db.commit()
    db.refresh(user)
    return user


@router.get("/enquiries", response_model=list[EnquiryResponse])
def list_all_enquiries(
    status_filter: Literal["new", "contacted", "scheduled", "closed"] | None = Query(
        default=None, alias="status"
    ),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> list[EnquiryResponse]:
    stmt = (
        select(Enquiry)
        .options(selectinload(Enquiry.property))
        .order_by(Enquiry.created_at.desc())
        .offset(offset)
        .limit(limit)
    )
    if status_filter:
        stmt = stmt.where(Enquiry.status == status_filter)
    rows = db.scalars(stmt).all()
    return [_serialize_enquiry(e) for e in rows]


class DocumentReviewRequest(BaseModel):
    status: Literal["verified", "rejected"]
    notes: str | None = Field(default=None, max_length=1000)
    mark_owner_verified: bool = False


@router.get("/documents", response_model=list[OwnerDocumentResponse])
def list_owner_documents(
    status_filter: Literal["pending", "verified", "rejected"] | None = Query(
        default=None, alias="status"
    ),
    db: Session = Depends(get_db),
) -> list[OwnerDocument]:
    stmt = select(OwnerDocument).order_by(OwnerDocument.created_at.desc())
    if status_filter:
        stmt = stmt.where(OwnerDocument.status == status_filter)
    return list(db.scalars(stmt).all())


@router.get("/documents/{document_id}/url")
def get_admin_document_signed_url(
    document_id: UUID,
    db: Session = Depends(get_db),
) -> dict[str, str]:
    doc = db.get(OwnerDocument, document_id)
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    return {"signed_url": create_signed_document_url(doc.object_key, expires_in=300)}


@router.patch("/documents/{document_id}", response_model=OwnerDocumentResponse)
def review_owner_document(
    document_id: UUID,
    payload: DocumentReviewRequest,
    admin: Profile = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> OwnerDocument:
    doc = db.get(OwnerDocument, document_id)
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    doc.status = payload.status
    doc.notes = payload.notes.strip() if payload.notes else None
    doc.reviewed_by = admin.id
    doc.reviewed_at = datetime.now(timezone.utc)

    if payload.status == "verified" and payload.mark_owner_verified:
        owner = db.get(Profile, doc.owner_id)
        if owner:
            owner.is_verified_owner = True

    db.commit()
    db.refresh(doc)
    return doc
