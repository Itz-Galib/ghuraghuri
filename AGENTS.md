# AGENTS.md — GhuraGhuri Travel Desk

Read this file fully before every task. It is the source of truth for stack, conventions, and rules.
If a task conflicts with this file, stop and ask. If this file is wrong, propose an edit; do not silently deviate.

## 1. Product in one paragraph

GhuraGhuri is a **single-agency travel management and booking platform** (Bangladesh, currency BDT).
Two experiences: a **public customer website** (browse packages, enquire, register, book, track bookings)
and an **owner dashboard** (enquiries, customers, packages, departures & seats, quotations, bookings, payments, reports, settings).
Core journey: `Enquiry -> Customer -> Quotation -> Booking -> Seat reservation -> Payment -> Confirmation`.
One owner account only. Data model must be **agency-scoped** so multi-agency SaaS is possible later.

Out of scope now (do NOT build, do NOT show in UI): Facebook/WhatsApp integrations, payment gateway, staff management,
multi-agency admin, subscriptions, numbered seat maps. Enquiry sources: `WEBSITE, PHONE, WALK_IN, REFERRAL, OTHER`.

## 2. Stack (fixed — do not swap without asking)

| Layer | Choice |
|---|---|
| Frontend | React 18 + TypeScript (strict) + Vite, React Router, TanStack Query, react-hook-form + zod, Tailwind CSS |
| Backend | Python 3.12, FastAPI, SQLAlchemy 2.x (async), Pydantic v2, Alembic |
| DB driver | `asyncpg` (app) and `psycopg` or sync URL for Alembic if needed |
| Database | **Neon PostgreSQL** (external, serverless) |
| Auth | Email/phone + password, argon2 hashing, JWT access token (short) + refresh token (httpOnly cookie), role-based |
| Images | Storage abstraction: `local` (offline dev, Docker volume) and `neon` (Neon Object Storage, S3-compatible, beta, via `boto3`). Never store image bytes in Postgres |
| Tests | pytest + pytest-asyncio + httpx; Vitest + Testing Library; Playwright optional for e2e |
| Lint/format | ruff + mypy (backend); eslint + prettier + `tsc --noEmit` (frontend) |
| Deploy | Backend: Render (Docker). Frontend: Vercel. DB: Neon. Local: Docker Compose |

## 3. Repository layout

```
ghuraghuri/
├─ AGENTS.md
├─ README.md
├─ docker-compose.yml
├─ .env.example                # committed, no real secrets
├─ neon.ts                     # Neon backend config, created by human-run `neon init` (do not edit by hand)
├─ .neon, package.json, node_modules/   # created at repo root by `neon init`; leave alone, gitignore node_modules, never merge with frontend/package.json
├─ .gitignore                  # must ignore .env, *.pem, uploads/
├─ docs/
│  ├─ ARCHITECTURE.md          # ERD, state machines, API plan
│  ├─ DECISIONS.md             # short ADR log
│  └─ DEPLOYMENT.md            # Neon, Render, Vercel steps + env vars
├─ backend/
│  ├─ Dockerfile
│  ├─ pyproject.toml
│  ├─ alembic.ini
│  ├─ alembic/versions/
│  ├─ app/
│  │  ├─ main.py               # app factory, CORS, routers, /health
│  │  ├─ core/                 # config, security, logging, errors, deps
│  │  ├─ db/                   # engine, session, base
│  │  ├─ models/               # SQLAlchemy models (one file per aggregate)
│  │  ├─ schemas/              # Pydantic request/response models
│  │  ├─ services/             # ALL business logic lives here
│  │  ├─ repositories/         # optional query helpers
│  │  ├─ api/v1/
│  │  │  ├─ public/            # no auth or customer auth
│  │  │  ├─ customer/          # customer-authenticated
│  │  │  └─ owner/             # owner-only (router-level dependency)
│  │  ├─ storage/              # StorageProvider: local, neon (S3 via boto3)
│  │  └─ cli.py                # seed-owner, expire-holds, etc.
│  └─ tests/
└─ frontend/
   ├─ Dockerfile               # multi-stage: dev + prod
   ├─ package.json
   ├─ vite.config.ts
   └─ src/
      ├─ app/                  # router, providers, layouts
      ├─ api/                  # client.ts (uses VITE_API_BASE_URL), generated types
      ├─ features/             # public/, auth/, owner/<module>/, customer/
      ├─ components/           # shared UI (Button, Table, EmptyState, ...)
      ├─ lib/                  # money, dates, phone helpers
      └─ types/
```

Routers stay thin: validate -> call service -> return schema. **No business logic in routers or React components.**

## 4. Running the project (must always work)

```bash
cp .env.example .env            # then fill DATABASE_URL (Neon) and secrets
docker compose up --build       # frontend :5173, backend :8000
docker compose run --rm migrate # apply Alembic migrations (explicit, one-shot)
docker compose run --rm backend python -m app.cli seed-owner   # creates the one owner from env
```

- Frontend: http://localhost:5173 — Backend: http://localhost:8000 — Docs: http://localhost:8000/docs — Health: `/health`
- `docker-compose.yml` services: `backend` (uvicorn --reload, source bind-mounted), `frontend` (vite dev --host, source bind-mounted),
  `migrate` (profile `tools`, runs `alembic upgrade head` once), optional `db` (local Postgres 16, profile `localdb`, used for tests and offline dev).
- Backend healthcheck on `/health`; frontend `depends_on` backend healthy.
- Migrations **never** run automatically on app startup or worker boot. Always an explicit command.
- Dockerfiles: non-root user, pinned base images, `.dockerignore` present, backend prod target works on Render (`$PORT` respected).
- Definition of "runs": `docker compose up --build` from a fresh clone + filled `.env` serves both apps with no extra manual steps beyond migrate + seed-owner.

## 5. Environment variables

Defined in `.env.example` (placeholders only). Backend validates them at startup via pydantic-settings and fails fast with a clear message.

```
# Backend
APP_ENV=development                 # development | production
# Injected by Neon (`neon deploy` / `neon init`). Do NOT hand-edit: the values are re-pulled and overwritten.
DATABASE_URL=                       # Neon pooled URL, postgresql://...?sslmode=require
DATABASE_URL_UNPOOLED=              # Neon direct URL, use for Alembic migrations
NEON_BRANCH=
NEON_BRANCH_ID=
# The backend settings code must normalise DATABASE_URL for asyncpg (scheme postgresql+asyncpg, sslmode=require -> ssl=require)
# and use DATABASE_URL_UNPOOLED for Alembic. Never ask the human to edit the URL by hand.
JWT_SECRET=change-me
JWT_ACCESS_MINUTES=15
JWT_REFRESH_DAYS=14
CORS_ORIGINS=http://localhost:5173  # comma-separated; prod = the real Vercel domain(s)
COOKIE_SECURE=false                 # true in production
OWNER_EMAIL=
OWNER_PASSWORD=                     # used only by seed-owner CLI
STORAGE_PROVIDER=local              # local | neon
# Injected by `neon deploy` (Neon Object Storage, S3-compatible):
AWS_ACCESS_KEY_ID=
AWS_SECRET_ACCESS_KEY=
AWS_ENDPOINT_URL_S3=
AWS_REGION=
BUCKET_NAME=                        # read the real bucket name from neon.ts; set it here only if neon.ts does not export it
PAYMENT_HOLD_MINUTES=60
# Frontend
VITE_API_BASE_URL=http://localhost:8000
```

Never hardcode `localhost` URLs in code. Never log `DATABASE_URL`, passwords, tokens, or full request bodies of auth routes.

## 6. Neon database rules

- Use a Neon **dev branch** for development and a **separate branch/project** for production. The agent only ever receives the dev URL.
- Never run destructive SQL against production. Never connect to production from the agent environment.
- Neon provisioning (`neon init`, `neon deploy`) is run by the human on the **dev branch**. The agent never runs `neon deploy`, never touches the production branch, and never edits `neon.ts` without asking. `neon deploy` writes credentials to `.env` (create an empty `.env` first, otherwise it writes `.env.local`); both are gitignored and passed to Docker via `env_file`.
- Production credentials exist only in Render/Vercel environment settings, never in files the agent can read.
- Neon Object Storage buckets are private by default and the feature is in beta: serve images via presigned GET URLs from the backend unless Neon docs show a supported public option. Check current Neon docs before assuming behaviour.
- Neon uses SSL; scale-to-zero means the first query may be slow: set connection `pool_pre_ping=True`, small pool, sensible timeouts, retry on connect.
- Pooled (PgBouncer) endpoint: disable prepared-statement caching for asyncpg (`statement_cache_size=0`) when using the pooled host.
- Concurrency-critical tests (seat reservation) need real Postgres: run them against the local `db` profile or a throwaway Neon branch.
- If a Neon MCP server / `neonctl` is available, use it only for dev-branch tasks (create branch, inspect schema). Never for production.

## 7. Backend architecture rules

**Agency scoping (SaaS-ready)**
- Table `agencies`. Every business table has `agency_id` (FK, indexed): packages, departures, enquiries, customers, quotations, bookings, payments, settings, audit_log.
- One agency row is created by `seed-owner`. A single dependency `get_current_agency()` resolves it from the authenticated owner; all queries filter by it.
- Roles enum: `OWNER`, `CUSTOMER` (leave `STAFF` reserved, unused). Owner-only router has a router-level `require_owner` dependency.

**General**
- Primary keys: UUID (v4/v7). Timestamps: `created_at`, `updated_at` (timezone-aware UTC). Store money as `NUMERIC(12,2)` in BDT; never float.
- Enums as Postgres enums or constrained strings with a single Python source of truth.
- Soft-delete/archive instead of hard delete for packages, customers, bookings.
- Standard error format: `{ "error": { "code": "...", "message": "...", "details": ... } }`. Request ID middleware, structured JSON logs.
- Pagination (`limit/offset` or cursor), sorting, and filtering on every list endpoint. Add indexes for each filter column.
- Version the API under `/api/v1`. Keep `/health` (checks DB with a lightweight query, returns app version).
- Rate limit auth and public enquiry endpoints (simple in-memory/DB-backed limiter is fine; document the limitation).
- Input validation in Pydantic; business validation in services. Phone numbers normalized to E.164 (BD `+880...`) via one helper.

**Packages**
- Status `DRAFT | PUBLISHED | ARCHIVED`; public API returns only PUBLISHED. Publishing requires: title, destination, cover image, base price, >=1 itinerary day.
- Child tables: `package_images` (url, caption, sort_order, is_cover, storage key), `itinerary_days`, `package_inclusions`, `package_exclusions` (structured rows with sort order).
- Slug per package, unique per agency.
- Image rows store the storage key, never a permanent signed URL; the API generates fresh URLs on read.

**Departures & seats**
- Fields: departure_date, return_date, booking_deadline, capacity, seats_booked (reserved + confirmed), status `OPEN | CLOSED | CANCELLED | COMPLETED`, optional price override.
- `available = capacity - seats_booked`. DB `CHECK (seats_booked >= 0 AND seats_booked <= capacity)`.
- Reserve seats with a single atomic statement: `UPDATE departures SET seats_booked = seats_booked + :n WHERE id=:id AND status='OPEN' AND capacity - seats_booked >= :n AND booking_deadline >= now() RETURNING ...` inside the booking transaction; 0 rows = not enough seats. (Alternative: `SELECT ... FOR UPDATE`.)
- Reducing capacity below `seats_booked` is rejected.
- Release seats on cancel/expiry in the same transaction as the status change. Seat releases must be idempotent (track `seats_released` flag or derive from booking state).

**Enquiries & customers**
- Enquiry statuses: `NEW, CONTACTED, QUOTATION_SENT, FOLLOW_UP, CONVERTED, LOST, CLOSED` with an allowed-transitions map in the service; invalid transitions return 409.
- Customer matching: by normalized phone first (and email if present); on a probable match, attach to the existing customer. Never assume phone proves identity: if name differs materially, surface a "possible match" for the owner to confirm instead of silently merging. Unique index on `(agency_id, phone_normalized)` only if you allow it safely; otherwise a non-unique index plus matching logic.
- Enquiry notes are an append-only `enquiry_notes` table (author, text, timestamp), not a single overwritten text field.
- Public enquiry endpoint creates the same enquiry via the same service as the owner's manual entry (`source=WEBSITE` vs others).

**Quotations**
- Linked to enquiry, customer, package, departure. Fields: travellers, price_per_traveller, discount, total (server-calculated), advance_required, valid_until, notes/terms, status `DRAFT | SENT | ACCEPTED | REJECTED | EXPIRED`, version number.
- Editing a sent quotation creates a new version; old versions remain readable.
- Accepting requires explicit owner action. Printable view: server-rendered HTML/PDF endpoint (or print-friendly frontend page).

**Bookings (one shared service)**
- `BookingService.create_booking(...)` is the ONLY way bookings are created (website, phone, walk-in, referral, other, quotation conversion). Never duplicate this logic.
- Statuses: `PENDING_PAYMENT, CONFIRMED, CANCELLED, EXPIRED, COMPLETED` with a documented state machine in `docs/ARCHITECTURE.md`.
- Human-readable booking number (e.g. `GG-2026-000123`) from a DB sequence.
- Price snapshot at booking time (per-traveller price, discount, total, advance) so later package edits never change old bookings.
- Payment hold: PENDING_PAYMENT bookings hold seats until `hold_expires_at`. Expiry is enforced lazily (checked whenever availability is calculated or a booking is touched) and by a CLI/endpoint `expire-holds` that an external free cron can call. Do not require a paid scheduler.
- Idempotency: unique `bookings.quotation_id` and `bookings.enquiry_id` (nullable, partial unique) to block duplicate conversion; accept an `Idempotency-Key` header for public booking creation.
- Booking events table (`booking_events`) for history: status changes, who did it, when, reason.

**Payments**
- `payments` is an append-only ledger: method (`BKASH, NAGAD, BANK_TRANSFER, CASH, OTHER`), amount, transaction reference, sender number, status `SUBMITTED | VERIFIED | REJECTED`, `rejection_reason`, `verified_by`, timestamps, optional proof image.
- A customer submission creates `SUBMITTED` only. Only the owner can `VERIFY` / `REJECT`. Owner can also record cash/manual payments (created directly as `VERIFIED` with an audit entry).
- Booking `amount_paid` is computed from VERIFIED payments only. Booking becomes CONFIRMED when verified payments >= required advance. Outstanding balance = total - verified.
- Never edit or delete payment rows; corrections are new reversing/adjustment rows or status transitions with audit trail.
- Unique constraint on `(agency_id, method, transaction_reference)` where reference is present, to prevent the same transaction ID being used twice.

**Audit & safety**
- `audit_log` (actor, action, entity, entity_id, before/after JSON, timestamp) for bookings, payments, quotations, package publish, settings.
- All state-changing owner endpoints are covered by authorization tests (customer token -> 403, no token -> 401).
- Never expose password hashes, tokens, or internal ids that should be private.

**Reports (SQL aggregates, consistent definitions)**
- Revenue received = sum of VERIFIED payments (not bookings totals). Cancelled/unpaid never counted as revenue.
- Outstanding = confirmed bookings' total minus verified payments.
- Also: bookings by status, package popularity (confirmed travellers), departure occupancy, enquiry-to-booking conversion rate. Date-range filters. Document each definition in `docs/ARCHITECTURE.md`.

## 8. Frontend rules

- TypeScript `strict: true`; no `any` without a comment. Generate API types from the backend OpenAPI schema (`openapi-typescript`) instead of hand-writing them.
- One `api/client.ts` using `import.meta.env.VITE_API_BASE_URL`; handles auth refresh and the standard error format.
- Route guards for UX only; the backend is the real security boundary. Owner routes under `/owner/*`, customer under `/account/*`.
- Every data screen has loading, error, and empty states. Forms use react-hook-form + zod with inline errors and disabled-while-submitting buttons.
- Owner nav exactly: Overview, Enquiries, Customers, Tour Packages, Departures & Seats, Bookings, Payments, Reports, Agency Settings.
- Public nav: Home, Explore Tours, Contact, Sign In, Register (+ My Bookings, My Profile, Sign Out when logged in).
- Responsive (mobile first), keyboard accessible, labelled inputs, sufficient contrast. Money shown via one `formatBDT()` helper; dates via one date helper (Asia/Dhaka display).
- No mock data in production code paths, no dead buttons, no Facebook/WhatsApp anywhere.

## 9. Testing requirements

- Backend: unit tests for services (pricing, state machines, phone normalization), API tests for every endpoint group, authorization tests, and a **concurrency test**: N parallel booking requests against a departure with limited capacity must never exceed capacity.
- Required scenario tests: duplicate conversion blocked, payment cannot confirm booking until verified, cancellation releases seats once, expired hold releases seats once.
- Frontend: component tests for forms/guards, `tsc --noEmit`, `eslint`, production `vite build`.
- Before declaring any phase done, run: `ruff check`, `mypy`, `pytest`, `npm run lint`, `npm run typecheck`, `npm test`, `npm run build`, and `docker compose up --build` smoke test.

## 10. Working rules for the agent

1. Work in phases (see MASTER_PROMPT.md). Do not start a phase until the previous one builds and its tests pass.
2. Small, focused commits with clear messages if git is available. Never commit `.env`, secrets, or uploads.
3. Do not invent features outside this file. Do not add dependencies casually; justify each in `docs/DECISIONS.md`.
4. Do not claim something works unless you ran it. Report failures honestly.
5. No destructive migrations. Every Alembic migration is reviewed, reversible where practical, and named clearly. Autogenerate output must be read and corrected.
6. After each phase report: what was implemented, files changed, migrations added, tests run + results, known limitations, required manual steps (env vars, deploy actions).
7. If blocked by something only the human can provide (Neon URL, storage keys), use the documented local fallback, say so, and continue.
8. Ask before: switching stack pieces, adding paid services, changing deployment architecture.

## 11. Definition of done (whole project)

The full scenario works end to end in Docker: owner logs in -> creates and publishes a package with images, itinerary, inclusions/exclusions, policies ->
creates a departure (capacity 20) -> customer views it and submits an enquiry -> owner sees it, prepares and approves a quotation ->
converts it to a booking (seats reserved) -> customer submits payment -> owner verifies -> booking CONFIRMED -> customer sees it in their account ->
dashboard metrics match the records. Plus: manual phone enquiry follows the same flow, overbooking is impossible, duplicate conversion is blocked,
customers cannot reach owner APIs, and no Facebook/WhatsApp or fake metrics appear anywhere.
