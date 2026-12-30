"""Promote an existing Supabase-authenticated profile to admin role.

Usage:
    python -m app.utils.promote_admin --email user@example.com
"""

import argparse
import sys

from sqlalchemy import select

from app.database.connection import get_session_factory
from app.database.models import Profile


def promote_to_admin(email: str) -> None:
    normalized = email.strip().lower()
    with get_session_factory()() as db:
        profile = db.scalar(select(Profile).where(Profile.email == normalized))
        if not profile:
            print(
                f"No profile found for '{normalized}'. Sign up via Supabase Auth first.",
                file=sys.stderr,
            )
            sys.exit(1)
        profile.role = "admin"
        profile.is_active = True
        db.commit()
        print(f"Promoted '{normalized}' (id={profile.id}) to role='admin'.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Promote a profile to admin.")
    parser.add_argument("--email", required=True, help="Registered email address")
    args = parser.parse_args()
    promote_to_admin(args.email)
