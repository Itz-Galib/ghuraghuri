# Session Handoff — GhuraGhuri Travel Desk

Date: 2026-11-27
Branch state: working tree only, **no git commits yet** (`master` has no commits, everything untracked).
Workspace: `E:\HOBBY\sideiiiies\in-projects\in-project-1\ghura-ghuri`

## What was wrong when the session started

- Repo was ~mid-Phase-3 state of the build, but Phases 4–6 were missing.
- Frontend had stub/placeholder pages for Enquiries, Customers, Overview, Bookings, Payments, Reports.
- Backend had real bugs that needed fixing.

## Bugs fixed in this session

1. **Money was serialized as JSON string** (`'21000' != 21000` test failure).
   - Added `backend/app/schemas/common.py`: `Money = Annotated[Decimal, PlainSerializer(float, return_type=float, when_used="json")]`.
   - Applied to package / quotation / departure money fields.

2. **Validation error handler crashed** — `RequestValidationError.errors()` in installed FastAPI version does not accept `include_url`, and error content contained non-JSON-serializable values.
   - `backend/app/core/middleware.py`: added `_json_safe()` sanitization; call `exc.errors()` without kwargs.

3. **Booking never auto-confirmed after payment verification.**
   - `backend/app/services/payment_service.py`: `_refresh_amount_paid` now runs `await db.flush()` before summing VERIFIED payments (session has `autoflush=False`).

## Backend implementation completed (Phase 4 core)

New files:
- `backend/app/models/booking.py` — `Booking` (agency-scoped, price snapshot, `hold_expires_at`, `seats_released`, idempotency/duplicate indexes).
- `backend/app/models/booking_event.py` — `BookingEvent`.
- `backend/app/models/payment.py` — `Payment` (ledger, unique `(agency_id, method, transaction_reference)` partial unique).
- `backend/app/schemas/booking.py`, `backend/app/schemas/report.py`, `backend/app/schemas/common.py`.
- `backend/app/services/booking_service.py` — single entry `create_booking` (atomic seat reservation UPDATE, idempotency, duplicate conversion guards, cancel, `expire_stale_holds`).
- `backend/app/services/payment_service.py`, `backend/app/services/report_service.py`.
- `backend/app/api/v1/owner/bookings.py`, `owner/payments.py`, `owner/reports.py`; `backend/app/api/v1/customer/bookings.py`; `backend/app/api/v1/public/agency.py`.
- `backend/alembic/versions/4ef61e0b76ea_create_bookings_payments_events_tables.py` → **MIGRATION APPLIED TO NEON DEV BRANCH** (head: `4ef61e0b76ea`).

Wired in: `main.py`, `owner/__init__.py`, `customer_service.py` (bookings count), `deps.py` (`require_customer`).

## Tests state (backend)

`backend/tests/test_bookings_and_payments.py`:
- ✅ booking_payment_lifecycle (fixed via payment flush bug; passing now)
- ✅ concurrent_bookings_never_oversell
- ✅ cancel_releases_seats_exactly_once
- ✅ expired_hold_releases_seats_exactly_once
- ✅ owner_endpoints_are_protected
- ❌ duplicate_quotation_conversion_blocked — **FIXED-ISH**: validation failed with `"Either customer_id or customer_name is required"`. The `OwnerBookingCreate` pydantic `model_validator` fires before the service can resolve the customer from `quotation_id`.

## Remaining known issues / next steps

1. **Fix `OwnerBookingCreate._require_customer`**: only require customer when `quotation_id` is absent; otherwise defer to service.
2. Run full backend suite: `cd backend; .\.venv\Scripts\python.exe -m pytest -q` (needs DB reachable; uses Neon dev branch via `.env`).
3. Frontend: create `eslint.config.js` (ESLint 9 flat config) or downgrade ESLint config; implement real Enquiries/Customers/Overview/Bookings/Payments/Reports pages (replace `frontend/src/features/owner/OwnerPlaceholders.tsx` and stub pages); wire routes.
4. Frontend: `npm run typecheck`, `npm run lint`, `npm run test -- --run`, `npm run build`.
5. Backend: `ruff check`, `mypy`, full `pytest`.
6. Docs: update `docs/ARCHITECTURE.md`, `README.md`, `docs/DEPLOYMENT.md`, `docs/DECISIONS.md`.
7. Acceptance scenario end-to-end per AGENTS.md §11; optional Playwright e2e.

## Useful commands

- Backend run: `backend/.venv/Scripts/python.exe -m app.main` (uvicorn), tests: `backend/.venv/Scripts/python.exe -m pytest`.
- DB: Neon dev branch (`ep-sweet-hat-bi9tfbq3-pooler...`, `NEON_BRANCH=dev`); migrations via Alembic, never auto-run.
- Frontend: `frontend/node_modules/.bin/...` scripts via `npm run ...`.

## Open items for other agents

- Do not touch `neon.ts`, `.env`, `neon init` outputs; don't run `neon deploy`.
- No destructive migrations.
- Business logic belongs in services, not routers/components.

now check this and do accordingly

Yes please — here is the text to give to the other agent so it can complete the remaining tasks:

```text
You are continuing work on the GhuraGhuri Travel Desk repository at:

E:\HOBBY\sideiiiies\in-projects\in-project-1\ghura-ghuri

Read `docs/SESSION_HANDOFF.md` first — it contains the exact state, bugs fixed, code added, tests run, and open TODOs from the previous session.

## Remaining tasks, in order

1. FIX THE LATEST BUG (blocking): `OwnerBookingCreate._require_customer` in
   `backend/app/schemas/booking.py` has a `@model_validator` that requires either
   `customer_id` or `customer_name`, but it runs before the service can resolve the
   customer from a `quotation_id`. As a result,
   `POST /api/v1/owner/bookings` with only `quotation_id` returns 422
   ("Either customer_id or customer_name is required") and duplicate-conversion
   protection can never be tested. Fix the validator so it only requires a customer
   when `quotation_id` is absent, and let `BookingService.create_booking` validate.

2. Re-run the backend test suite for the new booking/payment tests and the full suite:
   cd backend
   .\.venv\Scripts\python.exe -m pytest -q
   All tests in tests/test_bookings_and_payments.py should pass:
     test_booking_payment_lifecycle, test_concurrent_bookings_never_oversell,
     test_cancel_releases_seats_exactly_once, test_expired_hold_releases_seats_exactly_once,
     test_owner_endpoints_are_protected, test_duplicate_quotation_conversion_blocked.

3. Run all backend quality gates:
   cd backend
   .\.venv\Scripts\ruff.exe check .          # must pass
   .\.venv\Scripts\mypy.exe app             # must pass (strict)
   .\.venv\Scripts\python.exe -m pytest     # must pass

4. Frontend remaining work:
   - Add an ESLint 9 flat config (`eslint.config.js`) — currently `npm run lint` FAILS because
     ESLint 9 requires the flat config while the repo has `.eslintrc`.
   - Replace the stub pages: frontend/src/features/owner/OwnerPlaceholders.tsx and the
     stub Enquiries/Customers/Overview/Bookings/Payments/Reports pages with real implementations.
   - Implement customer "My Bookings" flow (list + detail + submit payment), owner bookings list/detail,
     owner payments queue (verify/reject/record manual), owner reports/dashboard, owner overview KPIs.
   - Then run: npm run typecheck, npm run lint, npm test, npm run build  (all must pass).

5. Final verification & docs:
   - Run the full backend check list from AGENTS.md section 9.
   - Update docs/ARCHITECTURE.md, docs/DECISIONS.md, docs/DEPLOYMENT.md, README.md.
   - Report: what was implemented, files changed, migrations added, tests run + results,
     known limitations, required manual steps (env vars, deploy actions).

## Hard rules (from AGENTS.md — must follow)
- Backend logic lives in services, not routers/components.
- No destructive migrations; Alembic migrations must be reviewed & reversible where practical.
- Money is stored as NUMERIC(12,2) in Decimal; JSON serialization of money should be numeric.
- Never log secrets/tokens; no real secrets committed.
- Do not touch neon.ts / .env / neon outputs; never run `neon deploy`; never touch production branch.
- Do not add dependencies casually; justify any new dependency in docs/DECISIONS.md.

## Stop and ask only if:
- a required test keeps failing after two honest fix attempts,
- something needs a secret/credential the agent must provide,
- an AGENTS.md rule conflicts with the task.
```
60334001920