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
`OWNER_PASSWORD`. Subsequent runs are fast (about 19–24 seconds for 21 tests).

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

Frontend API types are generated from the backend OpenAPI schema. After backend schema changes,
refresh `frontend/openapi.json` from `create_app().openapi()`, then run:

```bash
cd frontend
npm run generate:api
```

### Browser tests (Playwright)

Start the Docker stack first, then install Chromium once and run the browser suite:

```bash
cd frontend
npm run e2e:install
npm run e2e
```

Set `E2E_WEB_BASE_URL`, `E2E_API_BASE_URL`, `E2E_OWNER_EMAIL`, and `E2E_OWNER_PASSWORD` in the
shell before running `npm run e2e`. The first two default to the local Docker ports; the owner
credentials are required and are never committed. Screenshots are written to
`frontend/e2e-screenshots/`, which is gitignored.

## Final Verification (2026-11-27)

All gates were rerun after the final source changes:

| Command group | Result |
|---|---|
| `.\.venv\Scripts\ruff.exe check .` | `All checks passed!` (RC 0) |
| `.\.venv\Scripts\mypy.exe app` | `Success: no issues found in 71 source files` (RC 0) |
| `.\.venv\Scripts\python.exe -m pytest -q` | `21 passed, 1 warning` (RC 0) |
| `npm run lint`, `npm run typecheck` | RC 0 |
| `npm test -- --run`, `npm run build` | RC 0 |
| `docker compose config --quiet` | RC 0 |
| `docker compose up --build -d` | RC 0 |
| `docker compose run --rm migrate` | RC 0 |
| `docker compose run --rm backend python -m app.cli seed-owner` | RC 0 |
| `/health`, `/docs`, frontend `/` | HTTP 200 |

Health body: `{"status":"healthy","version":"0.1.0","database":"healthy","environment":"development"}`.

The AGENTS.md §11 end-to-end walkthrough was run against that Docker stack and passed **40 checks**:
package publish with image/itinerary/policies, public browse, website enquiry, quotation,
booking conversion with seat reservation, customer payment submission, owner verification,
confirmation, customer account visibility, duplicate conversion blocked, overbooking rejected,
manual phone flow, owner RBAC, and dashboard/report deltas matching the verified payment ledger.

### End-to-end walkthrough script

`scripts/acceptance_walkthrough.py` runs the same scenario against a running backend. It is
parameterised entirely through environment variables and contains no hardcoded URL, owner
credential, or test password. Customer credentials are generated randomly for each run.

| Variable | Meaning |
|---|---|
| `API_BASE_URL` | Backend base URL. For local Docker, reuse the value of `VITE_API_BASE_URL` from `.env`. |
| `OWNER_EMAIL` | Email of the seeded owner account. |
| `OWNER_PASSWORD` | Password of the seeded owner account. Never committed or printed. |

The script creates real packages, bookings, and payments, so run it only against a development
or test database.

Windows PowerShell:

```powershell
$env:API_BASE_URL = '<backend base URL>'
$env:OWNER_EMAIL = '<seeded owner email>'
$env:OWNER_PASSWORD = '<seeded owner password>'
.\backend\.venv\Scripts\python.exe scripts\acceptance_walkthrough.py
```

macOS / Linux:

```bash
export API_BASE_URL='<backend base URL>'
export OWNER_EMAIL='<seeded owner email>'
export OWNER_PASSWORD='<seeded owner password>'
backend/.venv/bin/python scripts/acceptance_walkthrough.py
```

A successful run ends with `ACCEPTANCE_SCENARIO=PASS (40 checks)` and exit code 0.

No Facebook/WhatsApp, fake metrics, dead buttons, or stub pages remain in `frontend/src`.

### Known limitations

- Frontend dependency audit findings are listed separately below; no non-breaking fix was available.
- Pytest emits a non-failing `StarletteDeprecationWarning` from `backend/app/services/package_service.py:395`.
- Vitest prints React Router v7 future-flag warnings; tests still pass.
- Auth/public-enquiry rate limiting is in-memory per worker, not distributed.
- Neon Object Storage is private, so package images are returned as fresh presigned GET URLs.
- Payment-hold expiry needs an external cron: use `python -m app.cli expire-holds`, or call
  `POST /api/v1/owner/bookings/expire-holds` with an owner token (it expires after 15 minutes).

### npm audit status

`npm audit` reports 9 findings. `npm audit fix` was run without `--force` and made no changes:
every fix is a semver-major upgrade, which is a breaking change and is out of scope here.

| Severity | Packages | Required breaking upgrade |
|---|---|---|
| Critical | `tinypool`, `vitest` | `vitest@5.1.2` |
| High | `vite`, `zod` | `vite@8.4.0`, `zod@4.6.7` |
| Moderate | `@vitest/mocker`, `esbuild`, `react-router`, `react-router-dom`, `vite-node` | `vitest@5.1.2`, `vite@8.4.0`, `react-router-dom@7.18.7` |

No new Alembic migration was added in this final step. Before deploying, fill `.env`, run the
explicit migrate and seed-owner commands, and set the Render/Vercel environment variables in
`docs/DEPLOYMENT.md`.
