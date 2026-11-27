# MASTER PROMPT — Build GhuraGhuri from scratch

Paste this whole file as the first message to your coding agent (Claude Code, Codex, Cursor, etc.),
after placing `AGENTS.md` in an empty project folder.

---

You are building **GhuraGhuri Travel Desk**, a single-agency travel management and booking platform, from scratch in this empty folder.
There is no existing repository and no existing database.

**First, read `AGENTS.md` completely.** It defines the stack, layout, rules, backend design, Docker setup and definition of done.
Follow it strictly. Everything below is the order of work.

## Autonomy

Work through all phases below in one continuous run. Do not stop for approval between phases.
Stop and ask me ONLY if: (a) something requires a secret/credential I must provide and no documented fallback exists,
(b) a rule in AGENTS.md conflicts with the task, or (c) a test keeps failing after two honest fix attempts and you need a decision.
After each phase print a short report (implemented, files changed, migrations, tests run + results, limitations, manual steps).

## Business context

One travel agency, one owner account. Customers browse packages, send enquiries, register, book, pay, and track bookings.
The owner runs everything from one dashboard. Core journey:
`Enquiry -> Customer -> Quotation -> Booking -> Seat reservation -> Payment -> Confirmation`.
Build the **business workflow first**, not just CRUD screens. Do not build Facebook/WhatsApp, payment gateways, staff management or multi-agency UI.
Keep the data model agency-scoped for the future (see AGENTS.md section 7).

## Phase 0 — Foundation and Docker (do this first, verify before continuing)

1. Create the repository layout from AGENTS.md section 3, `.gitignore`, `.env.example`, `README.md`.
2. Backend skeleton: FastAPI app factory, settings (pydantic-settings, fail fast), async SQLAlchemy engine for Neon (SSL, `pool_pre_ping`, pooled-host safe), Alembic configured, `/health` (with DB check), CORS from env, structured logging, standard error format.
3. Frontend skeleton: Vite + React + TS strict, Tailwind, Router, TanStack Query, `api/client.ts` using `VITE_API_BASE_URL`, a placeholder home page that calls `/health` and shows status.
4. `backend/Dockerfile`, `frontend/Dockerfile` (dev + prod stages), `docker-compose.yml` (`backend`, `frontend`, `migrate` one-shot, optional `db` local Postgres profile), `.dockerignore` files.
5. Write `docs/ARCHITECTURE.md` (ERD in Mermaid, state machines for enquiry/quotation/booking/payment, API endpoint plan, report definitions), `docs/DECISIONS.md`, `docs/DEPLOYMENT.md` (Neon, Render, Vercel steps and env vars).
6. **Verify:** `docker compose up --build` serves frontend on :5173 and backend on :8000, the frontend shows backend health, and `docker compose run --rm migrate` runs. If no Neon URL is available yet, use the `localdb` profile and say so. Neon provisioning (`neon init`/`neon deploy` on the dev branch) is done by me, not you: do not run it and do not touch the production branch. `neon init` already ran: `neon.ts`, `.neon`, a root `package.json` and `.env` (Neon-injected DATABASE_URL, DATABASE_URL_UNPOOLED, AWS_*) exist at the repo root. Leave them alone. Do not hand-edit those values: make the backend normalise DATABASE_URL for asyncpg in code and use DATABASE_URL_UNPOOLED for Alembic.

## Phase 1 — Auth and owner shell

- Models + migration: agencies, users (role OWNER/CUSTOMER), refresh tokens, agency_settings, audit_log.
- `python -m app.cli seed-owner` creates the agency and the single owner from env. No public owner registration.
- Customer register/login/logout/refresh, `GET /me`. Argon2 hashing, rate limiting on auth routes.
- Owner-only router dependency; tests proving customer token -> 403 and anonymous -> 401 on every owner route group.
- Frontend: public layout, customer sign in/register, owner layout with the exact 9-item nav, redirect owner to the owner dashboard after login, route guards (UX only).
- Agency Settings page (name, contact details, logo URL, default currency BDT, payment instructions shown to customers, e.g. bKash/Nagad/bank details).

## Phase 2 — Packages, images, departures

- Package CRUD with multi-section editor: basics, images (cover + gallery, captions, ordering, removal), itinerary days, inclusions, exclusions, pricing (base, discount, advance amount or %, currency, notes), policies, status DRAFT/PUBLISHED/ARCHIVED with publish validation.
- Storage abstraction: `local` provider for offline dev (Docker volume, served by backend) and `neon` provider (Neon Object Storage via `boto3`, using the AWS_* env vars and BUCKET_NAME). Buckets are private, so serve images through presigned URLs. Validate file type and size server-side. Document env vars. Test upload then fetch end to end.
- Departures: create/edit/close/cancel, capacity, seats_booked, booking deadline, optional price override; DB check constraints; cannot lower capacity below seats booked.
- Public API + pages: Home, Explore Tours (search/filter by destination/category/price), package detail with gallery, itinerary, inclusions/exclusions, departures with live availability.
- Owner pages: Tour Packages list + editor, Departures & Seats.

## Phase 3 — Enquiries, customers, quotations

- Phone normalization helper (BD E.164), customer matching service with "possible match" handling (see AGENTS.md).
- Enquiry service shared by the public form and owner manual entry; statuses with allowed transitions; append-only notes; follow-up date; search, filters, pagination.
- Customer directory and profile with enquiries, bookings, notes.
- Quotations: create from enquiry, versioning, server-calculated totals, validity date, explicit approval, printable view.
- Frontend: Enquiries (list, detail drawer/page, manual create), Customers (list, profile), quotation form + print page. Public Contact/enquiry form.

## Phase 4 — Bookings and payments (the critical core)

- `BookingService.create_booking` as the single entry point for website, manual and quotation-conversion bookings. Atomic seat reservation, price snapshot, booking number, hold expiry, idempotency, duplicate-conversion protection, booking events history.
- Cancellation with idempotent seat release; lazy + CLI hold expiry.
- Payments ledger per AGENTS.md: customer submits (SUBMITTED), owner verifies/rejects with reason, owner records cash/manual payments, outstanding balance, auditable history. Never mark paid on submission.
- Booking CONFIRMED only from verified payments reaching the required advance.
- Customer: book a tour, My Bookings, booking detail with payment status and submit-payment form (show agency payment instructions), My Profile.
- Owner: Bookings (list, detail, manual create, cancel), Payments (pending queue, verify/reject, history).
- Mandatory tests: concurrency test on capacity, duplicate conversion, payment-before-verification, cancel/expiry release exactly once, authorization.

## Phase 5 — Dashboard, reports, polish

- Overview: new enquiries, follow-ups due, pending bookings, upcoming departures, payments awaiting verification, total customers, total bookings, revenue received. All from real queries, helpful empty states.
- Reports with date filters and the definitions from `docs/ARCHITECTURE.md`: bookings (total/confirmed/cancelled), revenue received, outstanding, package popularity, departure occupancy, enquiry-to-booking conversion. Optional CSV export.
- Loading/error/empty states everywhere, form validation, responsive layouts, accessibility pass, remove any dead buttons or placeholder data. Confirm "Facebook" and "WhatsApp" appear nowhere in the UI.

## Phase 6 — Hardening and deployment readiness

- Run the full check list from AGENTS.md section 9; fix everything that fails.
- Run the full acceptance scenario (AGENTS.md section 11) end to end and report the result for each step. If you can, automate it as one e2e/API test.
- Finalize `README.md` (quick start with Docker, seeding the owner, running tests) and `docs/DEPLOYMENT.md`: Neon branch setup, Render service (Docker, env vars, explicit migrate step that does not need paid shell access, e.g. a one-off deploy command or a CI step), Vercel project (env vars, `VITE_API_BASE_URL`), production CORS, cookie settings, Neon Object Storage setup (production bucket and AWS_* vars set in Render, never in files), external free cron for `expire-holds`.
- Do not deploy anything and do not touch production. Prepare and document only.

## Final deliverable

When finished, give me: a summary of what exists, the exact commands to run it locally with Docker, the env vars I must fill in,
the results of every test/check you ran, the acceptance scenario result, known limitations, and a prioritized list of recommended next steps.
