from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.database.connection import get_db
from app.database.models import Favourite, Profile, Property
from app.modules.authentication.deps import get_current_profile
from app.modules.properties.schemas import PropertySummaryResponse
from app.modules.properties.service import property_load_options, serialize_property_summary

router = APIRouter(prefix="/favourites", tags=["favourites"])


@router.get("", response_model=list[PropertySummaryResponse])
def list_my_favourites(
    profile: Profile = Depends(get_current_profile),
    db: Session = Depends(get_db),
) -> list[PropertySummaryResponse]:
    rows = db.scalars(
        select(Favourite)
        .options(selectinload(Favourite.property).options(*property_load_options()))
        .where(Favourite.customer_id == profile.id)
        .order_by(Favourite.created_at.desc())
    ).all()
    return [
        serialize_property_summary(fav.property)
        for fav in rows
        if fav.property and fav.property.verification_status == "approved"
    ]


@router.post("/{property_id}", status_code=status.HTTP_201_CREATED)
def add_favourite(
    property_id: UUID,
    profile: Profile = Depends(get_current_profile),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    prop = db.get(Property, property_id)
    if not prop or prop.verification_status != "approved":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Approved property not found."
        )

    existing = db.scalar(
        select(Favourite).where(
            Favourite.customer_id == profile.id,
            Favourite.property_id == property_id,
        )
    )
    if not existing:
        db.add(Favourite(customer_id=profile.id, property_id=property_id))
        db.commit()
    return {"status": "saved", "property_id": str(property_id)}


@router.delete("/{property_id}", status_code=status.HTTP_200_OK)
def remove_favourite(
    property_id: UUID,
    profile: Profile = Depends(get_current_profile),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    fav = db.scalar(
        select(Favourite).where(
            Favourite.customer_id == profile.id,
            Favourite.property_id == property_id,
        )
    )
    if fav:
        db.delete(fav)
        db.commit()
    return {"status": "removed", "property_id": str(property_id)}
