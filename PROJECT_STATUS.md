# Project Progress

## Completed
- [x] Phase 1: Project structure, `.gitignore`, `README.md`, `PROJECT_STATUS.md`, Git (`main` + `develop`)
- [x] Phase 2: FastAPI infrastructure, Supabase PostgreSQL 17.12 & Auth JWKS verified
- [x] Phase 3: SQLAlchemy 2.0 ORM models, Alembic `0001_initial_schema` with RLS on all 9 `public` tables, idempotent reference seed (`18` amenities, `12` Barasat localities), admin promotion CLI
- [x] Phase 4: Modular FastAPI REST API + live Supabase Storage (`property-images` public, `owner-documents` private with signed URLs)
- [x] Initial admin account live & verified (`samiransasmal07@gmail.com`, `role='admin'`, `is_active=True`)
- [x] Phase 5: Modular vanilla HTML5/CSS3/ES-module frontend (rebranded as **OneBroker**, zero frameworks, zero hardcoded listings, XSS-escaped rendering, shared navbar/footer loader, Supabase Auth REST with token refresh)
- [x] Phase 6: SEO & Deployment Readiness:
  - Dynamic `GET /api/sitemap.xml` (public pages + active localities + approved/available properties only; tested in `test_seo.py`)
  - `frontend/robots.txt`, `frontend/js/utils/seo.js` (dynamic canonical tags, meta descriptions, Open Graph tags, JSON-LD `WebSite`/`SearchAction` & `Residence`/`Offer` structured data)
  - `backend/Dockerfile` (non-root `python:3.12-slim`), `render.yaml` (free tier Blueprint, no secrets committed), `frontend/_headers` (Cloudflare Pages security headers & `X-Robots-Tag: noindex, nofollow` on auth/dashboards)
  - Step-by-step Render + Cloudflare Pages + SEO deployment guide in `README.md`

## In Progress
- [ ] Phase 7: Production deployment & post-deploy verification

## Pending
- [ ] Push repository to GitHub (`main` + `develop`)
- [ ] Deploy backend (`backend/Dockerfile`) to Render free tier and set production env vars
- [ ] Deploy `frontend/` to Cloudflare Pages and configure API base URL + `robots.txt` sitemap URL
- [ ] Submit `sitemap.xml` in Google Search Console (once custom domain is live)
- [ ] Optional: Google Analytics integration (requires GA Measurement ID when ready)

## Missing Credentials
- Service: GitHub (Remote)
  - Required credential: Remote repository URL
  - Purpose: Push code for Render & Cloudflare Pages deployment
  - Status: Optional until deploying
- Service: Google Analytics / Search Console (optional)
  - Required credential: Measurement ID / domain verification tag
  - Purpose: Traffic & search indexing analytics
  - Status: Optional after domain is live

## Issues
- None. Local codebase, live Supabase PostgreSQL, Auth, Storage, SEO, and deployment configs are verified.

## Next Steps
- Push to GitHub and deploy OneBroker backend (Render) & frontend (Cloudflare Pages)
- Run full post-deploy checklist (HTTPS, CORS, login, owner listing, image upload, admin approval, enquiry)
