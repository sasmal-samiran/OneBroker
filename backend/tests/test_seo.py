from collections.abc import Generator
from uuid import uuid4
import xml.etree.ElementTree as ET

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database.connection import get_db, get_engine
from app.database.models import Profile, Property
from app.main import app


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    conn = get_engine().connect()
    outer_tx = conn.begin()
    session = Session(bind=conn, join_transaction_mode="create_savepoint")
    try:
        yield session
    finally:
        session.close()
        outer_tx.rollback()
        conn.close()


def test_sitemap_includes_localities_and_only_approved_properties(db_session: Session) -> None:
    owner_id = uuid4()
    db_session.execute(
        text(
            "INSERT INTO auth.users (id, aud, role, email, created_at, updated_at) "
            "VALUES (:id, 'authenticated', 'authenticated', 'seo-owner@example.com', now(), now())"
        ),
        {"id": owner_id},
    )
    db_session.add(
        Profile(
            id=owner_id,
            email="seo-owner@example.com",
            full_name="SEO Owner",
            role="owner",
        )
    )
    db_session.add(
        Property(
            owner_id=owner_id,
            name="Approved Sitemap PG",
            slug="approved-sitemap-pg-test",
            category="boys_pg",
            address="1 Station Road",
            locality="Champadali More",
            city="Barasat",
            monthly_rent=5000,
            room_type="private",
            gender_preference="male",
            verification_status="approved",
            is_available=True,
        )
    )
    db_session.add(
        Property(
            owner_id=owner_id,
            name="Pending Sitemap PG",
            slug="pending-sitemap-pg-test",
            category="boys_pg",
            address="2 Station Road",
            locality="Champadali More",
            city="Barasat",
            monthly_rent=5000,
            room_type="private",
            gender_preference="male",
            verification_status="pending",
            is_available=True,
        )
    )
    db_session.flush()

    def _override():
        yield db_session

    app.dependency_overrides[get_db] = _override
    try:
        res = TestClient(app).get("/api/sitemap.xml")
    finally:
        app.dependency_overrides.clear()

    assert res.status_code == 200
    assert "application/xml" in res.headers["content-type"]

    root = ET.fromstring(res.text)
    ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    locs = [el.text for el in root.findall("s:url/s:loc", ns)]

    assert any("Champadali%20More" in u for u in locs)
    assert any("approved-sitemap-pg-test" in u for u in locs)
    assert not any("pending-sitemap-pg-test" in u for u in locs)
