from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.database.models import Amenity, Location, Profile, Property
from app.modules.authentication.deps import get_optional_profile
from app.modules.properties.schemas import (
    AmenityResponse,
    LocationResponse,
    PropertyDetailResponse,
    PropertySummaryResponse,
)
from app.modules.properties.service import (
    property_load_options,
    serialize_property_detail,
    serialize_property_summary,
)

router = APIRouter(tags=["properties"])


@router.get("/locations", response_model=list[LocationResponse])
def list_locations(
    city: str | None = Query(default=None, max_length=100),
    popular_only: bool = Query(default=False),
    db: Session = Depends(get_db),
) -> list[Location]:
    stmt = select(Location).where(Location.is_active.is_(True))
    if city:
        stmt = stmt.where(Location.city.ilike(city.strip()))
    if popular_only:
        stmt = stmt.where(Location.is_popular.is_(True))
    stmt = stmt.order_by(Location.is_popular.desc(), Location.locality.asc())
    return list(db.scalars(stmt).all())


@router.get("/amenities", response_model=list[AmenityResponse])
def list_amenities(db: Session = Depends(get_db)) -> list[Amenity]:
    return list(db.scalars(select(Amenity).order_by(Amenity.name.asc())).all())


@router.get("/properties/featured", response_model=list[PropertySummaryResponse])
def list_featured_properties(
    city: str | None = Query(default=None, max_length=100),
    limit: int = Query(default=6, ge=1, le=20),
    db: Session = Depends(get_db),
) -> list[PropertySummaryResponse]:
    """Return real approved, available featured listings (empty list when none exist)."""
    stmt = (
        select(Property)
        .options(*property_load_options())
        .where(
            Property.verification_status == "approved",
            Property.is_available.is_(True),
        )
    )
    if city:
        stmt = stmt.where(Property.city.ilike(city.strip()))
    stmt = stmt.order_by(Property.is_featured.desc(), Property.created_at.desc()).limit(limit)
    rows = db.scalars(stmt).all()
    return [serialize_property_summary(p) for p in rows]


@router.get("/properties/{slug}", response_model=PropertyDetailResponse)
def get_property_by_slug(
    slug: str,
    viewer: Profile | None = Depends(get_optional_profile),
    db: Session = Depends(get_db),
) -> PropertyDetailResponse:
    prop = db.scalar(
        select(Property)
        .options(*property_load_options())
        .where(Property.slug == slug.strip())
    )
    if not prop:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Property not found."
        )

    is_privileged = viewer is not None and (
        viewer.role == "admin" or viewer.id == prop.owner_id
    )
    if prop.verification_status != "approved" and not is_privileged:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Property not found."
        )

    return serialize_property_detail(prop, include_moderation_notes=is_privileged)
