from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.rate_limit import rate_limit
from app.database.connection import get_db
from app.database.models import Enquiry, Profile, Property
from app.modules.authentication.deps import get_current_profile

router = APIRouter(prefix="/enquiries", tags=["enquiries"])


class EnquiryCreateRequest(BaseModel):
    property_id: UUID
    message: str = Field(min_length=10, max_length=2000)
    contact_name: str | None = Field(default=None, min_length=2, max_length=150)
    contact_phone: str = Field(min_length=8, max_length=20)
    contact_email: str | None = Field(default=None, max_length=255)


class EnquiryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    property_id: UUID
    property_name: str
    property_slug: str
    property_locality: str
    property_city: str
    customer_id: UUID
    owner_id: UUID
    message: str
    contact_name: str
    contact_phone: str
    contact_email: str | None
    status: str
    created_at: datetime
    updated_at: datetime


def _serialize_enquiry(e: Enquiry) -> EnquiryResponse:
    return EnquiryResponse(
        id=e.id,
        property_id=e.property_id,
        property_name=e.property.name,
        property_slug=e.property.slug,
        property_locality=e.property.locality,
        property_city=e.property.city,
        customer_id=e.customer_id,
        owner_id=e.owner_id,
        message=e.message,
        contact_name=e.contact_name,
        contact_phone=e.contact_phone,
        contact_email=e.contact_email,
        status=e.status,
        created_at=e.created_at,
        updated_at=e.updated_at,
    )


@router.post(
    "",
    response_model=EnquiryResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit(max_requests=10, window_seconds=60))],
)
def submit_enquiry(
    payload: EnquiryCreateRequest,
    profile: Profile = Depends(get_current_profile),
    db: Session = Depends(get_db),
) -> EnquiryResponse:
    prop = db.get(Property, payload.property_id)
    if not prop or prop.verification_status != "approved" or not prop.is_available:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Property is unavailable or does not exist.",
        )
    if prop.owner_id == profile.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot submit an enquiry on your own property.",
        )

    enquiry = Enquiry(
        customer_id=profile.id,
        property_id=prop.id,
        owner_id=prop.owner_id,
        message=payload.message.strip(),
        contact_name=(payload.contact_name or profile.full_name).strip(),
        contact_phone=payload.contact_phone.strip(),
        contact_email=(payload.contact_email or profile.email).strip().lower(),
        status="new",
    )
    db.add(enquiry)
    db.commit()

    saved = db.scalar(
        select(Enquiry).options(selectinload(Enquiry.property)).where(Enquiry.id == enquiry.id)
    )
    return _serialize_enquiry(saved)


@router.get("/me", response_model=list[EnquiryResponse])
def list_my_enquiries(
    profile: Profile = Depends(get_current_profile),
    db: Session = Depends(get_db),
) -> list[EnquiryResponse]:
    rows = db.scalars(
        select(Enquiry)
        .options(selectinload(Enquiry.property))
        .where(Enquiry.customer_id == profile.id)
        .order_by(Enquiry.created_at.desc())
    ).all()
    return [_serialize_enquiry(e) for e in rows]


@router.get("/{enquiry_id}", response_model=EnquiryResponse)
def get_enquiry(
    enquiry_id: UUID,
    profile: Profile = Depends(get_current_profile),
    db: Session = Depends(get_db),
) -> EnquiryResponse:
    enquiry = db.scalar(
        select(Enquiry).options(selectinload(Enquiry.property)).where(Enquiry.id == enquiry_id)
    )
    if not enquiry:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Enquiry not found.")
    if profile.role != "admin" and profile.id not in (enquiry.customer_id, enquiry.owner_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to view this enquiry.",
        )
    return _serialize_enquiry(enquiry)
