# OneBroker — PG & Rental Accommodation Marketplace

A production-oriented PG and rental accommodation marketplace connecting customers with PG owners, landlords, and independent room owners.

- **Initial launch market:** Barasat, West Bengal, India
- **Planned expansion:** Kolkata → West Bengal → India → International

## Technology Stack

| Layer | Technology |
| :--- | :--- |
| Frontend | HTML5, CSS3, Vanilla JavaScript (ES Modules), Fetch API |
| Backend | Python 3.12, FastAPI, SQLAlchemy 2.0, Pydantic, Alembic, Uvicorn |
| Database & Auth | PostgreSQL (Supabase), Supabase Auth |
| Storage | Supabase Storage (public property media + private verification docs) |
| Hosting | Cloudflare Pages (frontend), Render (backend), Cloudflare DNS/CDN |
| Version Control | Git & GitHub (`main`, `develop`, `feature/*`, `bugfix/*`) |

## Project Structure

```text
platform/
├── .gitignore
├── README.md
├── PROJECT_STATUS.md
├── backend/
│   ├── .env.example
│   ├── requirements.txt
│   ├── app/
│   │   ├── core/                # Config, security (Supabase JWT), shared utilities
│   │   ├── database/            # SQLAlchemy engine/session, base, ORM models
│   │   ├── modules/
│   │   │   ├── authentication/
│   │   │   ├── users/
│   │   │   ├── properties/
│   │   │   ├── search/
│   │   │   ├── enquiries/
│   │   │   ├── favourites/
│   │   │   ├── owners/
│   │   │   └── admin/
│   │   ├── services/            # External service integrations (e.g., Supabase Storage)
│   │   └── utils/
│   ├── migrations/              # Alembic database migrations
│   └── tests/                   # Automated pytest suite
└── frontend/
    ├── assets/
    │   ├── images/
    │   ├── icons/
    │   └── fonts/
    ├── components/              # Reusable HTML fragments (navbar, footer, cards)
    ├── css/                     # Shared tokens, layout, page, and responsive styles
    ├── js/
    │   ├── modules/             # Feature modules (search, filters, properties, etc.)
    │   └── utils/               # Validation, formatting, notifications
    └── pages/                   # HTML pages (home, search, details, auth, dashboards)
```

## Environment Configuration

Copy `backend/.env.example` to `backend/.env` and fill in your real credentials:

```powershell
Copy-Item backend\.env.example backend\.env
```

Never commit `backend/.env` or place secret keys (database URL, JWT secret, R2 secret keys, Supabase service-role key) in frontend JavaScript.

## Local Development Setup

### Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Once Phase 2 (`backend/app/main.py` and `.env`) is configured:

```powershell
uvicorn app.main:app --reload --port 8000
```

### Frontend

Plain static HTML/CSS/JS ES modules served from `frontend/`:

```powershell
python -m http.server 5500 --directory frontend
```

## Deployment (Render + Cloudflare Pages — Free Tier)

### 1. Backend on Render
1. Push this repository to GitHub (keep `main` for stable releases, `develop` for active work).
2. On Render, create a new **Web Service** connected to the repo (or use `render.yaml` Blueprint) with:
   - Root directory: `backend`
   - Runtime: **Docker** (`backend/Dockerfile`)
   - Plan: **Free**
   - Health check path: `/api/health`
3. Add these environment variables in Render (never commit them):
   - `APP_NAME=OneBroker`
   - `APP_ENV=production`
   - `DEBUG=false`
   - `API_PREFIX=/api`
   - `ALLOWED_ORIGINS=https://<your-pages-domain>`
   - `SITE_BASE_URL=https://<your-pages-domain>`
   - `DATABASE_URL=<Supabase Session Pooler URI with postgresql+psycopg://>`
   - `SUPABASE_URL=<Supabase Project URL>`
   - `SUPABASE_ANON_KEY=<Supabase publishable/anon key>`
   - `SUPABASE_JWT_SECRET=<Supabase JWT secret>`
   - `SUPABASE_SERVICE_ROLE_KEY=<Supabase service_role key>`
   - `SUPABASE_PUBLIC_BUCKET=property-images`
   - `SUPABASE_PRIVATE_BUCKET=owner-documents`
4. Verify `https://<your-render-url>/api/health` returns `{"status":"ok","database":"connected",...}`.

### 2. Frontend on Cloudflare Pages
1. Create a Cloudflare Pages project linked to the same GitHub repository:
   - Build command: *(none — plain static HTML/CSS/JS)*
   - Build output directory: `frontend`
2. Set `window.APP_API_BASE_URL = "https://<your-render-url>/api"` (or configure a Cloudflare route `/api/*` proxying to Render).
3. Update `frontend/robots.txt` with `Sitemap: https://<your-render-url>/api/sitemap.xml`.
4. `frontend/_headers` automatically applies security headers and `X-Robots-Tag: noindex, nofollow` on auth and dashboard pages.

### 3. Post-Deploy Checklist
- Run `alembic upgrade head` against production DB (already applied if pointing to the same Supabase project).
- Sign up with the admin email and run `python -m app.utils.promote_admin --email <admin-email>`.
- Verify HTTPS, CORS, login/logout, property submission, image upload to `property-images`, private document signed URL in `owner-documents`, admin approval, search, and enquiry submission.
- Submit `sitemap.xml` in Google Search Console once your custom domain is live.
