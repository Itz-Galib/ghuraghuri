# Architecture Decision Records (ADR)

## ADR-001: Technology Stack Selection
- **Context**: Need a maintainable, high-performance web platform for GhuraGhuri with a clear separation of concerns, strong typing, and simple local and cloud deployment.
- **Decision**:
  - Backend: Python 3.12, FastAPI, SQLAlchemy 2.0 (async), Pydantic v2, Alembic.
  - Frontend: React 18, TypeScript (strict), Vite, Tailwind CSS, TanStack Query, react-hook-form + zod.
  - Database: Neon PostgreSQL (Serverless).
- **Consequences**: Standardized modern stack with strict schema validation and high developer velocity.

## ADR-002: Agency-Scoped Multi-Tenant Ready Data Model
- **Context**: Platform is currently single-agency for Bangladesh, but future expansion to multi-agency SaaS must not require a complete rewrite.
- **Decision**: Every business table includes an `agency_id` foreign key. A single `get_current_agency()` dependency resolves the agency context for all authenticated queries.
- **Consequences**: Future multi-tenancy requires only exposing agency registration and routing logic without database schema migrations.

## ADR-003: Neon SSL and Pooled Connection Handling
- **Context**: Neon uses PgBouncer for connection pooling and enforces SSL (`sslmode=require`). PgBouncer endpoints cannot use prepared statement caches in asyncpg, and asyncpg does not accept `channel_binding=require`.
- **Decision**:
  - Automatically normalize `DATABASE_URL` in the backend settings for asyncpg (`postgresql+asyncpg://`, replace `sslmode=require` with `ssl=require`, remove `channel_binding`).
  - Configure asyncpg with `statement_cache_size=0` on pooled hosts.
  - Use `DATABASE_URL_UNPOOLED` directly for Alembic migrations.
- **Consequences**: Zero manual URL manipulation required from users; rock-solid connection pooling.

## ADR-004: Atomic Seat Reservation Strategy
- **Context**: Concurrent booking requests must never overbook departure capacity.
- **Decision**: Perform an atomic `UPDATE departures SET seats_booked = seats_booked + :travellers WHERE id = :departure_id AND status = 'OPEN' AND capacity - seats_booked >= :travellers AND booking_deadline >= now() RETURNING id` inside the booking transaction.
- **Consequences**: Enforces exact capacity limits with zero race conditions without requiring table-level exclusive locks.

## ADR-005: Storage Provider Abstraction
- **Context**: Image uploads must work seamlessly in local offline development as well as production using Neon Object Storage (S3-compatible).
- **Decision**: Abstract storage behind a `StorageProvider` interface with two implementations: `LocalStorageProvider` (persisted to Docker volume) and `NeonStorageProvider` (boto3 against Neon S3 endpoint). Neon buckets are private by default; presigned GET URLs are generated for client access.
- **Consequences**: No cloud dependency during local development; secure, private asset hosting in production.

## ADR-006: ESLint 9 Flat Config Without New Dependencies
- **Context**: ESLint 9 no longer reads `.eslintrc*`, so `npm run lint` failed with "ESLint couldn't find an eslint.config.(js|mjs|cjs) file". A previous session claimed to have added a flat config, but `dir frontend` confirmed the file did not exist.
- **Decision**: Add `frontend/eslint.config.js` built only from packages already declared in `frontend/package.json`: `@typescript-eslint/parser`, `@typescript-eslint/eslint-plugin`, `eslint-plugin-react-hooks`, and `eslint-plugin-react-refresh`. Browser globals are declared inline in the config instead of adding the `globals` package. No dependencies were added (so none needed justification as a new stack piece).
- **Consequences**: `npm run lint`, `npm run typecheck`, `npm test -- --run`, and `npm run build` all pass. The two pre-existing lint findings were fixed in source: an untyped `as any` cast in `PackageEditorPage.tsx` was replaced with the explicit tab union, and the intentionally colocated `useAuth` hook has a documented one-line rule exception.

## ADR-007: Generate Frontend API Types From the Backend OpenAPI Schema
- **Context**: AGENTS.md requires API types to be generated from the backend OpenAPI schema instead of hand-written. The new owner, public, and customer screens consume many response shapes; hand-maintained duplicates would drift from FastAPI/Pydantic and hide server-side money calculations.
- **Decision**: Add `openapi-typescript` (v7) as a frontend devDependency and an `npm run generate:api` script. Export `frontend/openapi.json` from `app.main.create_app().openapi()`, generate `frontend/src/types/api.generated.ts`, and keep small hand-written aliases/option arrays in `frontend/src/types/domain.ts`. Screens display server-provided fields such as `final_price`, `total_amount`, `amount_paid`, and `balance_due`; they never compute money.
- **Consequences**: A build-time-only dependency is added (no runtime bundle cost), and schema changes require regenerating both `frontend/openapi.json` and `src/types/api.generated.ts`. Backend API gaps discovered while wiring real screens were fixed in the schemas/services before regeneration: package `final_price`, customer detail enquiries/bookings, and the enquiry follow-up endpoint.

## ADR-008: Playwright Browser Verification Against the Docker Stack
- **Context**: API tests and unit tests cannot catch browser-only failures such as missing CORS headers on a 500 response, route-guarded pages that never render, console exceptions, or broken detail navigation. Manual browser checks are not repeatable and do not scale to every owner/customer/public page.
- **Decision**: Add `@playwright/test` (v1.65.1) as a frontend devDependency with Chromium as the only browser project. `frontend/e2e/env.ts` reads `E2E_WEB_BASE_URL`, `E2E_API_BASE_URL`, `E2E_OWNER_EMAIL`, and `E2E_OWNER_PASSWORD` from the environment; no base URL or credential is hardcoded in test logic, and required credentials fail fast when missing. Generated screenshots, traces, and reports go to gitignored `frontend/e2e-screenshots/`, `frontend/e2e-results/`, and `frontend/playwright-report/`.
- **Consequences**: `npm run e2e:install` downloads Chromium once; `npm run e2e` runs against an already running Docker stack. The dev-only dependency does not enter the production bundle. Browser tests now exercise the real frontend, real API, and real database, so they can detect integration defects that backend pytest cannot.

## ADR-009: Refresh Presence Cookie and Bootstrap Request Deduplication
- **Context**: The browser crawl exposed two session-hydration problems in development: anonymous visitors always issued a `/api/v1/auth/refresh` request that returned an expected 401 (surfacing as a console error / HTTP failure), and React StrictMode mounted `AuthProvider` twice, racing two rotating refresh requests where one could invalidate the other.
- **Decision**: The backend sets a non-secret, non-httpOnly `refresh_session=1` cookie beside the httpOnly `refresh_token` on login/register/refresh and deletes both on logout. The frontend reads only this presence hint, skips the refresh probe when it is absent, and shares a single module-level bootstrap promise so StrictMode's double mount cannot double-consume the rotating token.
- **Consequences**: Anonymous page loads make no refresh request and emit no expected-401 noise. The actual refresh token remains unreadable by JavaScript, and a successful page load establishes exactly one refresh request even under StrictMode. A backend test asserts the presence cookie on registration; the Playwright crawl verifies the full owner/customer/public route matrix has zero console errors, uncaught exceptions, or HTTP >=400 responses.
