from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.core.security import get_token_claims
from app.database.connection import get_db
from app.database.models import Profile
from app.modules.authentication.deps import get_current_profile

router = APIRouter(prefix="/auth", tags=["authentication"])


class AuthSyncRequest(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    phone: str | None = Field(default=None, max_length=20)
    # Only customer or owner may be self-selected on initial signup; admin is strictly server-side.
    account_type: Literal["customer", "owner"] = "customer"


class ProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: str
    full_name: str
    phone: str | None
    role: str
    is_active: bool
    is_verified_owner: bool
    created_at: datetime
    updated_at: datetime


@router.post("/sync", response_model=ProfileResponse, status_code=status.HTTP_200_OK)
def sync_profile(
    payload: AuthSyncRequest,
    claims: dict[str, Any] = Depends(get_token_claims),
    db: Session = Depends(get_db),
) -> Profile:
    """Create a profile on first Supabase login; never overwrites an existing user's role."""
    user_id = UUID(claims["sub"])
    email = str(claims.get("email", "")).strip().lower()
    if not email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Authenticated token does not include an email address.",
        )

    existing = db.get(Profile, user_id)
    if existing:
        if not existing.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Your account has been deactivated.",
            )
        return existing

    metadata = claims.get("user_metadata") or {}
    raw_name = payload.full_name or metadata.get("full_name") or email.split("@")[0]
    full_name = str(raw_name).strip()[:150] or "User"

    profile = Profile(
        id=user_id,
        email=email,
        full_name=full_name,
        phone=payload.phone.strip() if payload.phone else None,
        role=payload.account_type,
        is_active=True,
        is_verified_owner=False,
    )
    db.add(profile)
    db.commit()
    db.refresh(profile)
    return profile


@router.get("/me", response_model=ProfileResponse)
def get_me(profile: Profile = Depends(get_current_profile)) -> Profile:
    return profile
