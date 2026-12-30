from collections.abc import Callable
from typing import Any
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.core.security import bearer_scheme, get_token_claims, verify_supabase_token
from app.database.connection import get_db
from app.database.models import Profile


def get_current_profile(
    claims: dict[str, Any] = Depends(get_token_claims),
    db: Session = Depends(get_db),
) -> Profile:
    """Load the authenticated user's profile from PostgreSQL and enforce active status."""
    user_id = UUID(claims["sub"])
    profile = db.get(Profile, user_id)
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile not initialized. Call /api/auth/sync first.",
        )
    if not profile.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account has been deactivated.",
        )
    return profile


def get_optional_profile(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Profile | None:
    """Return the authenticated profile when a valid Bearer token is provided, else None."""
    if not credentials or credentials.scheme.lower() != "bearer":
        return None
    try:
        claims = verify_supabase_token(credentials.credentials)
    except HTTPException:
        return None
    profile = db.get(Profile, UUID(claims["sub"]))
    if profile and not profile.is_active:
        return None
    return profile


def require_roles(*allowed_roles: str) -> Callable[[Profile], Profile]:
    """Enforce backend RBAC using the role stored in PostgreSQL."""

    def _checker(profile: Profile = Depends(get_current_profile)) -> Profile:
        if profile.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to perform this action.",
            )
        return profile

    return _checker
