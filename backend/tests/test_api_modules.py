from collections.abc import Generator
from uuid import UUID, uuid4

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import get_token_claims
from app.database.connection import get_db, get_engine
from app.database.models import OwnerDocument
from app.main import app
from app.services.storage import delete_object

TINY_PNG = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
    b"\x08\x06\x00\x00\x00\x1f\x15c4\x00\x00\x00\rIDATx\x9cc`\x00\x00\x00"
    b"\x02\x00\x01\xe2!\xbc3\x00\x00\x00\x00IEND\xaeB`\x82"
)


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    """Run every test inside a real PostgreSQL transaction rolled back afterward."""
    conn = get_engine().connect()
    outer_tx = conn.begin()
    session = Session(bind=conn, join_transaction_mode="create_savepoint")
    try:
        yield session
    finally:
        session.close()
        outer_tx.rollback()
        conn.close()


def _insert_temp_auth_user(db: Session, user_id: UUID, email: str) -> None:
    db.execute(
        text(
            "INSERT INTO auth.users (id, aud, role, email, created_at, updated_at) "
            "VALUES (:id, 'authenticated', 'authenticated', :email, now(), now())"
        ),
        {"id": user_id, "email": email},
    )
    db.flush()


def _client_for(db: Session, user_id: UUID | None = None, email: str = "") -> TestClient:
    def _override_db():
        yield db

    app.dependency_overrides[get_db] = _override_db
    if user_id is not None:
        app.dependency_overrides[get_token_claims] = lambda: {
            "sub": str(user_id),
            "email": email,
        }
    else:
        app.dependency_overrides.pop(get_token_claims, None)
    return TestClient(app)


@pytest.fixture(autouse=True)
def clear_overrides() -> Generator[None, None, None]:
    yield
    app.dependency_overrides.clear()


def test_public_endpoints_and_empty_marketplace(db_session: Session) -> None:
    client = _client_for(db_session)

    locs = client.get("/api/locations?city=Barasat&popular_only=true")
    assert locs.status_code == 200
    assert len(locs.json()) >= 6

    amenities = client.get("/api/amenities")
    assert amenities.status_code == 200
    assert len(amenities.json()) >= 18

    featured = client.get("/api/properties/featured?city=Barasat")
    assert featured.status_code == 200
    assert featured.json() == []

    search = client.get("/api/search?city=Barasat&page=1&page_size=12")
    assert search.status_code == 200
    assert search.json()["total"] == 0
    assert search.json()["items"] == []


def test_unauthenticated_protected_endpoints_return_401(db_session: Session) -> None:
    client = _client_for(db_session)
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/owners/properties").status_code == 401
    assert client.get("/api/favourites").status_code == 401
    assert client.get("/api/enquiries/me").status_code == 401
    assert client.get("/api/admin/stats").status_code == 401


def test_end_to_end_marketplace_workflow_and_rbac(db_session: Session) -> None:
    owner_id, cust_id, other_id, admin_id = uuid4(), uuid4(), uuid4(), uuid4()
    _insert_temp_auth_user(db_session, owner_id, "owner-test@example.com")
    _insert_temp_auth_user(db_session, cust_id, "cust-test@example.com")
    _insert_temp_auth_user(db_session, other_id, "other-test@example.com")
    _insert_temp_auth_user(db_session, admin_id, "admin-test@example.com")

    # 1. Self-registering as admin is rejected by schema validation
    c = _client_for(db_session, owner_id, "owner-test@example.com")
    bad_sync = c.post("/api/auth/sync", json={"full_name": "Bad", "account_type": "admin"})
    assert bad_sync.status_code == 422

    # 2. Owner, customer, other, and admin profile sync
    r = c.post("/api/auth/sync", json={"full_name": "Test Owner", "account_type": "owner"})
    assert r.status_code == 200 and r.json()["role"] == "owner"

    c_cust = _client_for(db_session, cust_id, "cust-test@example.com")
    r = c_cust.post("/api/auth/sync", json={"full_name": "Test Customer", "account_type": "customer"})
    assert r.status_code == 200 and r.json()["role"] == "customer"

    # Re-syncing as owner cannot escalate existing customer role
    r = c_cust.post("/api/auth/sync", json={"full_name": "Test Customer", "account_type": "owner"})
    assert r.status_code == 200 and r.json()["role"] == "customer"

    # Customer blocked from owner & admin endpoints
    assert c_cust.get("/api/owners/properties").status_code == 403
    assert c_cust.get("/api/admin/stats").status_code == 403

    # 3. Owner creates a property -> always starts as pending and hidden from public search
    c = _client_for(db_session, owner_id, "owner-test@example.com")
    create_res = c.post(
        "/api/owners/properties",
        json={
            "name": "Test Boys PG",
            "category": "boys_pg",
            "description": "Near station test description",
            "address": "12 Jessore Road, Barasat",
            "locality": "Champadali More",
            "city": "Barasat",
            "landmark": "Champadali Bus Stand",
            "monthly_rent": "5500.00",
            "security_deposit": "5500.00",
            "room_type": "double_sharing",
            "gender_preference": "male",
            "food_availability": "included",
            "available_beds": 3,
            "amenity_slugs": ["wifi", "ro-drinking-water"],
        },
    )
    assert create_res.status_code == 201, create_res.text
    prop = create_res.json()
    assert prop["verification_status"] == "pending"
    assert prop["is_featured"] is False
    prop_id = prop["id"]
    prop_slug = prop["slug"]

    # Public search & detail hide pending listing
    anon = _client_for(db_session)
    assert anon.get("/api/search?city=Barasat").json()["total"] == 0
    assert anon.get(f"/api/properties/{prop_slug}").status_code == 404

    # 4. Admin promotes profile server-side & approves listing
    c_admin = _client_for(db_session, admin_id, "admin-test@example.com")
    assert c_admin.post("/api/auth/sync", json={"full_name": "Admin", "account_type": "customer"}).status_code == 200
    db_session.execute(text("UPDATE profiles SET role = 'admin' WHERE id = :id"), {"id": admin_id})
    db_session.flush()

    stats_before = c_admin.get("/api/admin/stats").json()
    assert stats_before["pending_properties"] == 1

    # Reject requires reason
    assert (
        c_admin.patch(f"/api/admin/properties/{prop_id}/moderate", json={"action": "reject"}).status_code
        == 400
    )

    approve = c_admin.patch(
        f"/api/admin/properties/{prop_id}/moderate",
        json={"action": "approve", "is_featured": True},
    )
    assert approve.status_code == 200
    assert approve.json()["verification_status"] == "approved"
    assert approve.json()["is_featured"] is True

    # 5. Now visible in search with filters & pagination
    anon = _client_for(db_session)
    found = anon.get("/api/search?city=Barasat&category=boys_pg&max_rent=6000&amenity=wifi&amenity=ro-drinking-water")
    assert found.status_code == 200
    assert found.json()["total"] == 1
    assert anon.get("/api/search?amenity=ac").json()["total"] == 0
    assert anon.get(f"/api/properties/{prop_slug}").status_code == 200

    # 6. Customer saves favourite & submits enquiry
    c_cust = _client_for(db_session, cust_id, "cust-test@example.com")
    assert c_cust.post(f"/api/favourites/{prop_id}").status_code == 201
    assert len(c_cust.get("/api/favourites").json()) == 1

    enq = c_cust.post(
        "/api/enquiries",
        json={
            "property_id": prop_id,
            "message": "Interested in a double sharing bed next month.",
            "contact_phone": "9876543210",
        },
    )
    assert enq.status_code == 201, enq.text
    enq_id = enq.json()["id"]
    assert enq.json()["status"] == "new"

    # Unrelated user cannot view customer's enquiry
    c_other = _client_for(db_session, other_id, "other-test@example.com")
    c_other.post("/api/auth/sync", json={"full_name": "Other User", "account_type": "customer"})
    assert c_other.get(f"/api/enquiries/{enq_id}").status_code == 403

    # Owner views & updates enquiry status
    c_owner = _client_for(db_session, owner_id, "owner-test@example.com")
    assert len(c_owner.get("/api/owners/enquiries").json()) == 1
    upd_enq = c_owner.patch(
        f"/api/owners/enquiries/{enq_id}",
        json={"status": "contacted", "owner_notes": "Called customer"},
    )
    assert upd_enq.status_code == 200 and upd_enq.json()["status"] == "contacted"

    # 7. Quick rent/availability edit stays approved; core edit resets to pending
    avail = c_owner.patch(
        f"/api/owners/properties/{prop_id}/availability",
        json={"monthly_rent": "5800.00", "available_beds": 2},
    )
    assert avail.status_code == 200 and avail.json()["verification_status"] == "approved"

    core_edit = c_owner.patch(
        f"/api/owners/properties/{prop_id}",
        json={"name": "Renamed PG Listing"},
    )
    assert core_edit.status_code == 200 and core_edit.json()["verification_status"] == "pending"
    assert c_owner.delete(f"/api/owners/properties/{prop_id}").status_code == 200


def test_storage_image_and_private_document_flow(db_session: Session) -> None:
    owner_id, other_id, admin_id = uuid4(), uuid4(), uuid4()
    _insert_temp_auth_user(db_session, owner_id, "img-owner@example.com")
    _insert_temp_auth_user(db_session, other_id, "img-other@example.com")
    _insert_temp_auth_user(db_session, admin_id, "img-admin@example.com")

    c_owner = _client_for(db_session, owner_id, "img-owner@example.com")
    c_owner.post("/api/auth/sync", json={"full_name": "Img Owner", "account_type": "owner"})

    prop_res = c_owner.post(
        "/api/owners/properties",
        json={
            "name": "Storage Test PG",
            "category": "boys_pg",
            "address": "10 KNC Road, Barasat",
            "locality": "KNC Road",
            "city": "Barasat",
            "monthly_rent": "5000.00",
            "room_type": "private",
            "gender_preference": "male",
            "available_beds": 1,
        },
    )
    assert prop_res.status_code == 201
    prop_id = prop_res.json()["id"]

    # Reject spoofed content pretending to be PNG
    bad_img = c_owner.post(
        f"/api/owners/properties/{prop_id}/images",
        files={"file": ("fake.png", b"not really a png", "image/png")},
    )
    assert bad_img.status_code == 400

    # Upload real PNG to public bucket and verify live fetch + delete
    img_res = c_owner.post(
        f"/api/owners/properties/{prop_id}/images",
        files={"file": ("room.png", TINY_PNG, "image/png")},
        data={"alt_text": "Room view"},
    )
    assert img_res.status_code == 201, img_res.text
    img = img_res.json()
    assert img["is_primary"] is True
    assert httpx.get(img["url"], timeout=15).status_code == 200
    assert c_owner.delete(f"/api/owners/properties/{prop_id}/images/{img['id']}").status_code == 200

    # Upload private owner document, verify access control & signed URL, then clean up object
    doc_key = None
    try:
        doc_res = c_owner.post(
            "/api/owners/documents",
            data={"document_type": "ownership_proof"},
            files={"file": ("proof.png", TINY_PNG, "image/png")},
        )
        assert doc_res.status_code == 201, doc_res.text
        doc_id = doc_res.json()["id"]
        doc_row = db_session.get(OwnerDocument, UUID(doc_id))
        doc_key = doc_row.object_key

        signed = c_owner.get(f"/api/owners/documents/{doc_id}/url")
        assert signed.status_code == 200
        assert httpx.get(signed.json()["signed_url"], timeout=15).status_code == 200

        # Another owner cannot access someone else's document URL
        c_other = _client_for(db_session, other_id, "img-other@example.com")
        c_other.post("/api/auth/sync", json={"full_name": "Other Owner", "account_type": "owner"})
        assert c_other.get(f"/api/owners/documents/{doc_id}/url").status_code == 403

        # Admin verifies document and marks owner verified
        c_admin = _client_for(db_session, admin_id, "img-admin@example.com")
        c_admin.post("/api/auth/sync", json={"full_name": "Admin", "account_type": "customer"})
        db_session.execute(text("UPDATE profiles SET role = 'admin' WHERE id = :id"), {"id": admin_id})
        db_session.flush()
        review = c_admin.patch(
            f"/api/admin/documents/{doc_id}",
            json={"status": "verified", "mark_owner_verified": True},
        )
        assert review.status_code == 200 and review.json()["status"] == "verified"
    finally:
        if doc_key:
            delete_object(get_settings().supabase_private_bucket, doc_key)
