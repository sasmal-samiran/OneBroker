# Project Progress

## Completed
- [x] Phase 1: Project structure, `.gitignore`, `README.md`, `PROJECT_STATUS.md`, Git (`main` + `develop`)
- [x] Phase 2: FastAPI infrastructure, Supabase PostgreSQL 17.12 & Auth JWKS verified
- [x] Phase 3: SQLAlchemy 2.0 ORM models, Alembic `0001_initial_schema` with RLS on all 9 `public` tables, idempotent reference seed (`18` amenities, `12` Barasat localities), admin promotion CLI
- [x] Phase 4: Modular FastAPI REST API + live Supabase Storage (`property-images` public, `owner-documents` private with signed URLs)
- [x] Initial admin account live & verified (`samiransasmal07@gmail.com`, `role='admin'`, `is_active=True`)
- [x] Phase 5: Modular vanilla HTML5/CSS3/ES-module frontend (**OneBroker**, zero frameworks, zero hardcoded listings, subpath-safe for GitHub Pages)
- [x] Phase 6: Dynamic `GET /api/sitemap.xml`, `robots.txt`, JSON-LD structured data, `backend/Dockerfile`, `render.yaml`, `frontend/_headers`
- [x] Phase 7 (Production Deployment):
  - GitHub repo live: `https://github.com/sasmal-samiran/OneBroker.git` (`main` + `develop`)
  - Render backend live & verified: `https://onebroker-wra2.onrender.com` (`/api/health` -> `200`, DB connected, Auth & Storage enabled, CORS verified for `https://sasmal-samiran.github.io`, `sitemap.xml` -> `200`)
  - Frontend wired to live Render API (`frontend/js/config.js`) and `robots.txt` updated with live sitemap URL
  - GitHub Pages workflow ready: `https://sasmal-samiran.github.io/OneBroker/`

## Pending
- [ ] Verify GitHub Pages frontend loads live data cleanly once Actions workflow finishes
- [ ] Configure Custom SMTP in Supabase Auth (to remove the ~2 emails/hr built-in rate limit before public launch)
- [ ] End-to-end live QA: signup → owner listing → photo upload → admin approval → search → enquiry → mobile layout
- [ ] Optional: migrate frontend to Cloudflare Pages + custom domain + Google Search Console / Google Analytics

## Missing Credentials
- Service: Custom SMTP (for Supabase Auth)
  - Required credential: SMTP host/port/user/password from provider (e.g., Resend / Brevo)
  - Purpose: Production signup & password reset emails without free-tier built-in rate limits
  - Status: Optional for dev, recommended before public launch

## Issues
- Note: Render free tier spins down after inactivity (~30–60s cold start on first request).

## Next Steps
- Open `https://sasmal-samiran.github.io/OneBroker/` once GitHub Actions finishes and verify live localities & empty state load from Render
- Configure Custom SMTP in Supabase before inviting external owners/customers
