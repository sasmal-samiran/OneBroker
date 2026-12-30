from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.database.models import Amenity, Property, property_amenities
from app.modules.properties.schemas import (
    FoodAvailability,
    GenderPreference,
    PaginatedPropertiesResponse,
    PropertyCategory,
    RoomType,
)
from app.modules.properties.service import paginate_properties

router = APIRouter(prefix="/search", tags=["search"])


@router.get("", response_model=PaginatedPropertiesResponse)
def search_properties(
    q: str | None = Query(default=None, max_length=120),
    city: str | None = Query(default=None, max_length=100),
    locality: str | None = Query(default=None, max_length=120),
    landmark: str | None = Query(default=None, max_length=180),
    category: PropertyCategory | None = None,
    gender_preference: GenderPreference | None = None,
    room_type: RoomType | None = None,
    food_availability: FoodAvailability | None = None,
    min_rent: Decimal | None = Query(default=None, ge=0),
    max_rent: Decimal | None = Query(default=None, ge=0),
    amenity: list[str] = Query(default_factory=list),
    sort: Literal["newest", "rent_asc", "rent_desc"] = "newest",
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=12, ge=1, le=50),
    db: Session = Depends(get_db),
) -> PaginatedPropertiesResponse:
    """Paginated database-backed search over approved, available properties."""
    filters = [
        Property.verification_status == "approved",
        Property.is_available.is_(True),
    ]

    if q and q.strip():
        pattern = f"%{q.strip()}%"
        filters.append(
            or_(
                Property.name.ilike(pattern),
                Property.locality.ilike(pattern),
                Property.landmark.ilike(pattern),
                Property.city.ilike(pattern),
                Property.address.ilike(pattern),
            )
        )
    if city and city.strip():
        filters.append(Property.city.ilike(f"%{city.strip()}%"))
    if locality and locality.strip():
        filters.append(Property.locality.ilike(f"%{locality.strip()}%"))
    if landmark and landmark.strip():
        filters.append(Property.landmark.ilike(f"%{landmark.strip()}%"))
    if category:
        filters.append(Property.category == category)
    if gender_preference:
        filters.append(Property.gender_preference == gender_preference)
    if room_type:
        filters.append(Property.room_type == room_type)
    if food_availability:
        filters.append(Property.food_availability == food_availability)
    if min_rent is not None:
        filters.append(Property.monthly_rent >= min_rent)
    if max_rent is not None:
        filters.append(Property.monthly_rent <= max_rent)

    amenity_slugs = sorted({s.strip().lower() for s in amenity if s.strip()})
    if amenity_slugs:
        matching_ids = (
            select(property_amenities.c.property_id)
            .join(Amenity, Amenity.id == property_amenities.c.amenity_id)
            .where(Amenity.slug.in_(amenity_slugs))
            .group_by(property_amenities.c.property_id)
            .having(func.count(func.distinct(Amenity.slug)) == len(amenity_slugs))
        )
        filters.append(Property.id.in_(matching_ids))

    total = db.scalar(select(func.count(Property.id)).where(*filters)) or 0

    order_by = {
        "newest": Property.created_at.desc(),
        "rent_asc": Property.monthly_rent.asc(),
        "rent_desc": Property.monthly_rent.desc(),
    }[sort]

    stmt = select(Property).where(*filters).order_by(order_by)
    return paginate_properties(db, stmt, total, page, page_size)
