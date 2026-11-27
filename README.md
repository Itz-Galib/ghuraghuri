# GhuraGhuri Travel Desk

GhuraGhuri is a single-agency travel management and booking platform built for Bangladesh (BDT currency).
It provides a public customer website for browsing packages, enquiring, registering, booking, and tracking reservations, paired with an owner dashboard for managing packages, departures, enquiries, quotations, bookings, payments, and business reports.

## Tech Stack

- **Frontend**: React 18, TypeScript (strict), Vite, React Router, TanStack Query, react-hook-form, Zod, Tailwind CSS.
- **Backend**: Python 3.12, FastAPI, SQLAlchemy 2.x (async), Pydantic v2, Alembic.
- **Database**: Neon PostgreSQL (Serverless, SSL, Pooled/Unpooled connection support).
- **Storage**: Storage abstraction supporting `local` (offline/Docker volume) and `neon` (Neon Object Storage via S3 API/boto3).
- **Deployment**: Render (Docker Backend), Vercel (Frontend), Neon (Database).

## Quick Start (Docker)

1. Copy `.env.example` to `.env` and configure your credentials:
   ```bash
   cp .env.example .env
   ```
2. Build and start the services:
   ```bash
   docker compose up --build
   ```
3. In a separate terminal, apply database migrations:
   ```bash
   docker compose run --rm migrate
   ```
4. Seed the initial agency owner account:
   ```bash
   docker compose run --rm backend python -m app.cli seed-owner
   ```

Frontend is accessible at http://localhost:5173  
Backend API and OpenAPI docs are accessible at http://localhost:8000/docs  
Health check endpoint is at http://localhost:8000/health

## Running Tests

### Backend: isolated local test database

Backend tests **never** use `DATABASE_URL` (the shared Neon dev branch). They use
`TEST_DATABASE_URL`, which defaults to the `ghuraghuri_test` database in the local
Postgres `db` service. Pytest refuses to start if that URL resolves to the same
database as `DATABASE_URL`.

Start the local database (creates it on first run), then run pytest from the host:

```bash
docker compose --profile localdb up -d db
cd backend
.venv/Scripts/python.exe -m pytest -q          # Windows
# .venv/bin/python -m pytest -q                # macOS / Linux
```

On first run pytest creates `ghuraghuri_test` if needed, applies all Alembic
migrations to it, and seeds the deterministic owner account from `OWNER_EMAIL` /
`OWNER_PASSWORD`. Subsequent runs are fast (about 15–20 seconds for 18 tests).

To run the same tests inside Compose, point the test URL at the `db` service:

```bash
docker compose --profile localdb up -d db
docker compose --profile localdb run --rm \
  -e TEST_DATABASE_URL=postgresql://postgres:postgrespassword@db:5432/ghuraghuri_test \
  backend pytest -q
```

### Frontend

```bash
cd frontend
npm run typecheck
npm run lint
npm test -- --run
npm run build
```

Or inside Compose:

```bash
docker compose run --rm frontend npm run typecheck
docker compose run --rm frontend npm test
```
