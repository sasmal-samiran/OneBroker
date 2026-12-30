from math import ceil

from fastapi import HTTPException, status
from sqlalchemy import Select, select
from sqlalchemy.orm import Session, selectinload

from app.database.models import Amenity, Location, Property
from app.modules.properties.schemas import (
    AmenityResponse,
    PaginatedPropertiesResponse,
    PropertyDetailResponse,
    PropertyImageResponse,
    PropertySummaryResponse,
)


def property_load_options():
    return (
        selectinload(Property.images),
        selectinload(Property.amenities),
        selectinload(Property.owner),
    )


def _primary_image_url(prop: Property) -> str | None:
    if not prop.images:
        return None
    primary = next((img for img in prop.images if img.is_primary), None)
    return (primary or prop.images[0]).url


def serialize_property_summary(prop: Property) -> PropertySummaryResponse:
    return PropertySummaryResponse(
        id=prop.id,
        name=prop.name,
        slug=prop.slug,
        category=prop.category,
        locality=prop.locality,
        city=prop.city,
        state=prop.state,
        landmark=prop.landmark,
        monthly_rent=prop.monthly_rent,
        security_deposit=prop.security_deposit,
        room_type=prop.room_type,
        gender_preference=prop.gender_preference,
        food_availability=prop.food_availability,
        available_beds=prop.available_beds,
        is_available=prop.is_available,
        is_featured=prop.is_featured,
        verification_status=prop.verification_status,
        primary_image_url=_primary_image_url(prop),
        amenities=[AmenityResponse.model_validate(a) for a in prop.amenities],
        created_at=prop.created_at,
    )


def serialize_property_detail(
    prop: Property, *, include_moderation_notes: bool = False
) -> PropertyDetailResponse:
    summary = serialize_property_summary(prop)
    return PropertyDetailResponse(
        **summary.model_dump(),
        owner_id=prop.owner_id,
        location_id=prop.location_id,
        description=prop.description,
        address=prop.address,
        pincode=prop.pincode,
        rules=prop.rules,
        rejection_reason=prop.rejection_reason if include_moderation_notes else None,
        images=[PropertyImageResponse.model_validate(img) for img in prop.images],
        owner_name=prop.owner.full_name if prop.owner else None,
        owner_verified=prop.owner.is_verified_owner if prop.owner else False,
        updated_at=prop.updated_at,
    )


def resolve_amenities(db: Session, slugs: list[str]) -> list[Amenity]:
    if not slugs:
        return []
    normalized = sorted({s.strip().lower() for s in slugs if s.strip()})
    found = db.scalars(select(Amenity).where(Amenity.slug.in_(normalized))).all()
    found_slugs = {a.slug for a in found}
    missing = [s for s in normalized if s not in found_slugs]
    if missing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unknown amenity slug(s): {', '.join(missing)}",
        )
    return list(found)


def validate_location_id(db: Session, location_id) -> Location | None:
    if location_id is None:
        return None
    location = db.get(Location, location_id)
    if not location or not location.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Selected location is invalid or inactive.",
        )
    return location


def paginate_properties(
    db: Session, stmt: Select[tuple[Property]], total: int, page: int, page_size: int
) -> PaginatedPropertiesResponse:
    offset = (page - 1) * page_size
    rows = db.scalars(
        stmt.options(*property_load_options()).offset(offset).limit(page_size)
    ).all()
    return PaginatedPropertiesResponse(
        items=[serialize_property_summary(p) for p in rows],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=ceil(total / page_size) if total else 0,
    )
