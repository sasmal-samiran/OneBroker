from sqlalchemy import text

from app.database.connection import get_engine

EXPECTED_TABLES = {
    "profiles",
    "locations",
    "amenities",
    "properties",
    "property_images",
    "property_amenities",
    "favourites",
    "enquiries",
    "owner_documents",
}


def test_schema_tables_and_rls_enabled() -> None:
    with get_engine().connect() as conn:
        rows = conn.execute(
            text(
                "SELECT tablename, rowsecurity FROM pg_tables "
                "WHERE schemaname = 'public'"
            )
        ).all()

    rls_map = {name: enabled for name, enabled in rows}
    assert EXPECTED_TABLES.issubset(rls_map.keys())
    for table in EXPECTED_TABLES:
        assert rls_map[table] is True, f"RLS must be enabled on public.{table}"


def test_profiles_links_to_auth_users() -> None:
    with get_engine().connect() as conn:
        exists = conn.execute(
            text(
                "SELECT EXISTS ("
                "  SELECT 1 FROM pg_constraint "
                "  WHERE conname = 'fk_profiles_auth_user'"
                ")"
            )
        ).scalar_one()
    assert exists is True


def test_reference_seed_present_and_no_test_rows_leaked() -> None:
    with get_engine().connect() as conn:
        amenities_count = conn.execute(text("SELECT count(*) FROM amenities")).scalar_one()
        locations_count = conn.execute(text("SELECT count(*) FROM locations")).scalar_one()
        leaked_profiles = conn.execute(
            text("SELECT count(*) FROM profiles WHERE email LIKE '%@example.com'")
        ).scalar_one()
        leaked_properties = conn.execute(
            text(
                "SELECT count(*) FROM properties "
                "WHERE slug LIKE '%-sitemap-pg-test' OR name IN ('Test Boys PG', 'Storage Test PG')"
            )
        ).scalar_one()

    assert amenities_count >= 18
    assert locations_count >= 12
    assert leaked_profiles == 0
    assert leaked_properties == 0
