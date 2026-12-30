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

## Deployment (Planned)

- **Frontend:** Cloudflare Pages (deploy `frontend/` directory)
- **Backend:** Render (FastAPI via `Dockerfile` / Uvicorn)
- **Database & Auth:** Supabase (free tier)
- **Object Storage:** Supabase Storage (free tier — public `property-images` + private `owner-documents`)

Full deployment verification steps will be added in the deployment phase.
