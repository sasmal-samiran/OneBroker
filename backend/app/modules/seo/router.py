from urllib.parse import quote
from xml.sax.saxutils import escape

from fastapi import APIRouter, Depends, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.database.connection import get_db
from app.database.models import Location, Property

router = APIRouter(tags=["seo"])


def _url_entry(loc: str, priority: str = "0.7", lastmod: str | None = None) -> str:
    lastmod_tag = f"<lastmod>{escape(lastmod)}</lastmod>" if lastmod else ""
    return (
        "<url>"
        f"<loc>{escape(loc)}</loc>"
        f"{lastmod_tag}"
        f"<priority>{priority}</priority>"
        "</url>"
    )


@router.get("/sitemap.xml")
def dynamic_sitemap(db: Session = Depends(get_db)) -> Response:
    """Generate sitemap.xml containing public pages, active localities, and approved listings only."""
    base = get_settings().site_base_url or "http://localhost:5500"
    entries = [
        _url_entry(f"{base}/", priority="1.0"),
        _url_entry(f"{base}/pages/search.html", priority="0.9"),
    ]

    locations = db.scalars(
        select(Location)
        .where(Location.is_active.is_(True))
        .order_by(Location.city.asc(), Location.locality.asc())
    ).all()
    for loc in locations:
        url = (
            f"{base}/pages/search.html?city={quote(loc.city)}"
            f"&locality={quote(loc.locality)}"
        )
        entries.append(_url_entry(url, priority="0.8"))

    properties = db.scalars(
        select(Property)
        .where(
            Property.verification_status == "approved",
            Property.is_available.is_(True),
        )
        .order_by(Property.updated_at.desc())
        .limit(5000)
    ).all()
    for prop in properties:
        url = f"{base}/pages/property-details.html?slug={quote(prop.slug)}"
        lastmod = prop.updated_at.date().isoformat() if prop.updated_at else None
        entries.append(_url_entry(url, priority="0.8", lastmod=lastmod))

    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        f'{"".join(entries)}'
        "</urlset>"
    )
    return Response(content=xml, media_type="application/xml")
