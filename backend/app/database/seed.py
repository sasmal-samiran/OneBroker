"""Idempotent reference data seeder (standard amenities & Barasat localities).

Does NOT create fake users or fake property listings.
Run: python -m app.database.seed
"""

from sqlalchemy import select

from app.database.connection import get_session_factory
from app.database.models import Amenity, Location

STANDARD_AMENITIES: list[tuple[str, str]] = [
    ("Wi-Fi", "wifi"),
    ("AC", "ac"),
    ("Fan", "fan"),
    ("Attached Bathroom", "attached-bathroom"),
    ("Geyser", "geyser"),
    ("Power Backup", "power-backup"),
    ("RO Drinking Water", "ro-drinking-water"),
    ("Parking", "parking"),
    ("CCTV Security", "cctv-security"),
    ("Laundry", "laundry"),
    ("Washing Machine", "washing-machine"),
    ("Kitchen Access", "kitchen-access"),
    ("Refrigerator", "refrigerator"),
    ("Study Table", "study-table"),
    ("Wardrobe", "wardrobe"),
    ("Housekeeping", "housekeeping"),
    ("Lift", "lift"),
    ("Balcony", "balcony"),
]

BARASAT_LOCALITIES: list[dict[str, object]] = [
    {
        "city": "Barasat",
        "locality": "Barasat Railway Station Area",
        "landmark": "Barasat Junction Railway Station",
        "slug": "barasat-railway-station-area",
        "is_popular": True,
    },
    {
        "city": "Barasat",
        "locality": "Champadali More",
        "landmark": "Champadali Bus Stand",
        "slug": "barasat-champadali-more",
        "is_popular": True,
    },
    {
        "city": "Barasat",
        "locality": "Dakbunglow More",
        "landmark": "Dakbunglow Crossing",
        "slug": "barasat-dakbunglow-more",
        "is_popular": True,
    },
    {
        "city": "Barasat",
        "locality": "Colony More",
        "landmark": "Colony More Crossing",
        "slug": "barasat-colony-more",
        "is_popular": True,
    },
    {
        "city": "Barasat",
        "locality": "Kazipara",
        "landmark": "Kazipara Market",
        "slug": "barasat-kazipara",
        "is_popular": True,
    },
    {
        "city": "Barasat",
        "locality": "Nabapally",
        "landmark": "Nabapally Main Road",
        "slug": "barasat-nabapally",
        "is_popular": True,
    },
    {
        "city": "Barasat",
        "locality": "KNC Road",
        "landmark": "K.N.C. Road",
        "slug": "barasat-knc-road",
        "is_popular": True,
    },
    {
        "city": "Barasat",
        "locality": "Hridaypur",
        "landmark": "Hridaypur Railway Station",
        "slug": "barasat-hridaypur",
        "is_popular": False,
    },
    {
        "city": "Barasat",
        "locality": "Bamungachi",
        "landmark": "Bamungachi Railway Station",
        "slug": "barasat-bamungachi",
        "is_popular": False,
    },
    {
        "city": "Barasat",
        "locality": "Moyna",
        "landmark": "Moyna Road",
        "slug": "barasat-moyna",
        "is_popular": False,
    },
    {
        "city": "Barasat",
        "locality": "Jessore Road",
        "landmark": "Jessore Road",
        "slug": "barasat-jessore-road",
        "is_popular": True,
    },
    {
        "city": "Barasat",
        "locality": "Banamalipur",
        "landmark": "Banamalipur",
        "slug": "barasat-banamalipur",
        "is_popular": False,
    },
]


def seed_reference_data() -> dict[str, int]:
    added_amenities = 0
    added_locations = 0

    with get_session_factory()() as db:
        existing_amenity_slugs = set(db.scalars(select(Amenity.slug)).all())
        for name, slug in STANDARD_AMENITIES:
            if slug not in existing_amenity_slugs:
                db.add(Amenity(name=name, slug=slug))
                added_amenities += 1

        existing_location_slugs = set(db.scalars(select(Location.slug)).all())
        for item in BARASAT_LOCALITIES:
            if item["slug"] not in existing_location_slugs:
                db.add(Location(**item))
                added_locations += 1

        db.commit()

    return {"amenities_added": added_amenities, "locations_added": added_locations}


if __name__ == "__main__":
    result = seed_reference_data()
    print(f"Seed complete: {result}")
