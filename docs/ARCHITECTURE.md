# GhuraGhuri Architecture Documentation

## 1. System Overview

GhuraGhuri Travel Desk is a single-agency travel management and booking platform built with:
- **Frontend**: React 18, TypeScript (strict), Vite, TanStack Query, React Router, Tailwind CSS.
- **Backend**: FastAPI, SQLAlchemy 2.0 (async), Pydantic v2, asyncpg, Alembic.
- **Database**: Neon PostgreSQL (Serverless), agency-scoped schema.
- **Storage**: Storage provider abstraction supporting `local` disk storage and `neon` Object Storage (S3-compatible via boto3).

The platform serves two interfaces:
1. **Public/Customer Website**: Browse packages, enquire, register, book, pay, and track bookings.
2. **Owner Dashboard**: Manage agency settings, packages, departures, enquiries, customers, quotations, bookings, payments, and financial reports.

---

## 2. Entity-Relationship Diagram (ERD)

```mermaid
erDiagram
    agencies ||--o{ users : "has"
    agencies ||--o| agency_settings : "configures"
    agencies ||--o{ packages : "offers"
    agencies ||--o{ departures : "schedules"
    agencies ||--o{ customers : "serves"
    agencies ||--o{ enquiries : "receives"
    agencies ||--o{ quotations : "issues"
    agencies ||--o{ bookings : "records"
    agencies ||--o{ payments : "receives"
    agencies ||--o{ audit_log : "logs"

    packages ||--o{ package_images : "contains"
    packages ||--o{ itinerary_days : "details"
    packages ||--o{ package_inclusions : "includes"
    packages ||--o{ package_exclusions : "excludes"
    packages ||--o{ departures : "schedules"

    departures ||--o{ bookings : "reserves"

    enquiries ||--o{ enquiry_notes : "contains"
    enquiries ||--o| customers : "links_to"
    enquiries ||--o{ quotations : "generates"
    enquiries ||--o| bookings : "converts_to"

    customers ||--o{ bookings : "places"
    customers ||--o{ enquiries : "makes"
    customers ||--o{ quotations : "receives"

    quotations ||--o| bookings : "converts_to"

    bookings ||--o{ payments : "receives"
    bookings ||--o{ booking_events : "tracks"

    users ||--o{ refresh_tokens : "has"

    agencies {
        uuid id PK
        string name
        string slug UK
        string email
        string phone
        timestamp created_at
        timestamp updated_at
    }

    users {
        uuid id PK
        uuid agency_id FK
        string email UK
        string phone_normalized
        string password_hash
        string full_name
        string role "OWNER | CUSTOMER | STAFF"
        boolean is_active
        timestamp created_at
        timestamp updated_at
    }

    packages {
        uuid id PK
        uuid agency_id FK
        string title
        string slug
        string destination
        text description
        numeric base_price
        numeric discount
        numeric advance_amount
        numeric advance_percentage
        string currency
        text booking_policy
        text cancellation_policy
        string status "DRAFT | PUBLISHED | ARCHIVED"
        timestamp created_at
        timestamp updated_at
    }

    departures {
        uuid id PK
        uuid agency_id FK
        uuid package_id FK
        date departure_date
        date return_date
        timestamp booking_deadline
        integer capacity
        integer seats_booked
        numeric price_override
        string status "OPEN | CLOSED | CANCELLED | COMPLETED"
        timestamp created_at
        timestamp updated_at
    }

    enquiries {
        uuid id PK
        uuid agency_id FK
        uuid customer_id FK
        uuid package_id FK
        string customer_name
        string phone_normalized
        string email
        integer travellers
        text notes
        string source "WEBSITE | PHONE | WALK_IN | REFERRAL | OTHER"
        string status "NEW | CONTACTED | QUOTATION_SENT | FOLLOW_UP | CONVERTED | LOST | CLOSED"
        timestamp follow_up_date
        timestamp created_at
        timestamp updated_at
    }

    quotations {
        uuid id PK
        uuid agency_id FK
        uuid enquiry_id FK
        uuid customer_id FK
        uuid package_id FK
        uuid departure_id FK
        string quotation_number
        integer version
        integer travellers
        numeric price_per_traveller
        numeric discount
        numeric total
        numeric advance_required
        timestamp valid_until
        text terms_conditions
        string status "DRAFT | SENT | ACCEPTED | REJECTED | EXPIRED"
        timestamp created_at
        timestamp updated_at
    }

    bookings {
        uuid id PK
        uuid agency_id FK
        uuid customer_id FK
        uuid departure_id FK
        uuid package_id FK
        uuid quotation_id FK
        uuid enquiry_id FK
        string booking_number UK
        integer travellers
        numeric price_per_traveller
        numeric discount
        numeric total_amount
        numeric advance_required
        numeric amount_paid
        timestamp hold_expires_at
        string status "PENDING_PAYMENT | CONFIRMED | CANCELLED | EXPIRED | COMPLETED"
        string source "WEBSITE | PHONE | WALK_IN | REFERRAL | OTHER"
        timestamp created_at
        timestamp updated_at
    }

    payments {
        uuid id PK
        uuid agency_id FK
        uuid booking_id FK
        string payment_method "BKASH | NAGAD | BANK_TRANSFER | CASH | OTHER"
        numeric amount
        string transaction_reference
        string sender_number
        string status "SUBMITTED | VERIFIED | REJECTED"
        string rejection_reason
        uuid verified_by FK
        timestamp verified_at
        string proof_image_key
        timestamp created_at
        timestamp updated_at
    }
```

---

## 3. State Machines

### 3.1 Enquiry State Machine

```mermaid
stateDiagram-v2
    [*] --> NEW: Created (Website or Manual)
    NEW --> CONTACTED: Contact made with customer
    NEW --> CLOSED: Dropped immediately
    CONTACTED --> QUOTATION_SENT: Quotation generated & sent
    CONTACTED --> FOLLOW_UP: Awaiting response
    CONTACTED --> LOST: Customer declined
    QUOTATION_SENT --> FOLLOW_UP: Follow up on quotation
    QUOTATION_SENT --> CONVERTED: Booking confirmed
    QUOTATION_SENT --> LOST: Quotation rejected
    FOLLOW_UP --> QUOTATION_SENT: Revised quotation sent
    FOLLOW_UP --> CONVERTED: Booking created
    FOLLOW_UP --> LOST: No progress
    CONVERTED --> [*]
    LOST --> CLOSED: Closed out
    CLOSED --> [*]
```

### 3.2 Quotation State Machine

```mermaid
stateDiagram-v2
    [*] --> DRAFT: Created by Owner
    DRAFT --> SENT: Approved and dispatched to customer
    DRAFT --> REJECTED: Abandoned
    SENT --> ACCEPTED: Customer/Owner accepts
    SENT --> REJECTED: Customer declines
    SENT --> EXPIRED: valid_until passed
    ACCEPTED --> [*]: Converted to booking
    REJECTED --> [*]
    EXPIRED --> [*]
```

### 3.3 Booking State Machine

```mermaid
stateDiagram-v2
    [*] --> PENDING_PAYMENT: Created (Seats atomically held)
    PENDING_PAYMENT --> CONFIRMED: Verified payments >= advance_required
    PENDING_PAYMENT --> EXPIRED: hold_expires_at passed (Seats released)
    PENDING_PAYMENT --> CANCELLED: Customer or Owner cancels (Seats released)
    CONFIRMED --> COMPLETED: Tour departure finished
    CONFIRMED --> CANCELLED: Cancelled before trip (Seats released)
    EXPIRED --> [*]
    CANCELLED --> [*]
    COMPLETED --> [*]
```

### 3.4 Payment State Machine

```mermaid
stateDiagram-v2
    [*] --> SUBMITTED: Customer submits transaction
    [*] --> VERIFIED: Owner records cash / direct payment
    SUBMITTED --> VERIFIED: Owner verifies transaction in bank/MFS
    SUBMITTED --> REJECTED: Invalid reference / wrong amount
    VERIFIED --> [*]: Adds to verified amount_paid
    REJECTED --> [*]: Excluded from amount_paid
```

---

## 4. Implemented API Endpoints

All paths below are relative to `/api/v1`; `/health` is unversioned. Owner routers declare
`Depends(require_owner)` at router level, so anonymous requests receive 401 and customer tokens
receive 403 before a service is called. Auth and public enquiry routes are rate limited
(in-memory limit; safe for one worker, not a distributed limiter).

### 4.1 Auth (`/auth`)
- `POST /register`: Register a `CUSTOMER` user and create/link the agency-scoped `Customer` record (see §6).
- `POST /login`: Log in; returns a short-lived access token and sets the refresh token in an httpOnly cookie.
- `POST /refresh`: Rotate the refresh cookie and return a new access token.
- `POST /logout`: Revoke the refresh token.
- `GET /me`, `PUT /me`: Read and update the current user's profile.

### 4.2 Public (`/public`)
- `GET /packages`: List `PUBLISHED` packages; filters: `destination`, `min_price`, `max_price`, `search`, `limit`, `offset`.
- `GET /packages/{slug}`: Full package detail (gallery, itinerary, inclusions, exclusions, policies, server-calculated `final_price`).
- `GET /packages/{slug}/departures`: Bookable `OPEN` departures with a future `booking_deadline` and `capacity > seats_booked`. Sold-out departures are deliberately hidden from this public list; use the owner detail endpoint to inspect them.
- `POST /enquiries`: Website enquiry (`source=WEBSITE`) through the same service used by owner manual entry.
- `GET /agency/info`: Agency contact details and payment instructions shown on the customer payment form.

### 4.3 Customer (`/customer`)
- `GET /bookings`, `POST /bookings`: List own bookings; create a booking with `Idempotency-Key` support.
- `GET /bookings/{booking_id}`, `POST /bookings/{booking_id}/cancel`: Detail and cancellation (seat release is idempotent).
- `POST /bookings/{booking_id}/payments`: Submit a payment; it is always created as `SUBMITTED`.

### 4.4 Owner (`/owner`)
- `GET /dashboard/overview`: Dashboard KPI aggregates.
- `GET /reports?date_from=&date_to=`: Detailed metrics (see §5).
- **Agency Settings**: `GET /settings`, `PUT /settings`.
- **Packages**: `GET /packages`, `POST /packages`, `GET /packages/{id}`, `PUT /packages/{id}`, `POST /packages/{id}/publish`, `POST /packages/{id}/archive`, `POST /packages/{id}/images`, `DELETE /packages/{id}/images/{image_id}`.
- **Departures**: `GET /departures`, `POST /departures`, `GET /departures/{id}`, `PUT /departures/{id}`, `POST /departures/{id}/status`.
- **Enquiries**: `GET /enquiries`, `POST /enquiries`, `GET /enquiries/{id}`, `PATCH /enquiries/{id}/status`, `PATCH /enquiries/{id}/follow-up`, `POST /enquiries/{id}/notes`, `POST /enquiries/{id}/confirm-customer`.
- **Customers**: `POST /customers`, `GET /customers`, `GET /customers/{id}` (includes related enquiries, quotations, and bookings).
- **Quotations**: `POST /quotations`, `GET /quotations`, `GET /quotations/{id}`, `PUT /quotations/{id}` (new version when sent), `POST /quotations/{id}/send`, `POST /quotations/{id}/accept`, `GET /quotations/{id}/printable`.
- **Bookings**: `GET /bookings`, `POST /bookings` (manual or quotation conversion), `POST /bookings/expire-holds`, `GET /bookings/{id}`, `POST /bookings/{id}/cancel`, `POST /bookings/{id}/payments` (owner records cash/direct payments as `VERIFIED`).
- **Payments**: `GET /payments`, `POST /payments/{payment_id}/verify`, `POST /payments/{payment_id}/reject`.

---

## 5. Report Definitions

1. **Revenue Received**:
   $$\text{Revenue} = \sum \text{amount of all payments with } \text{status} = \text{'VERIFIED'}$$
   - Cancelled or unverified payments are never included.
2. **Outstanding Balance**:
   $$\text{Outstanding} = \sum_{\text{confirmed bookings}} (\text{booking total} - \text{verified amount paid})$$
3. **Package Popularity**:
   Number of confirmed travellers grouped by package over a specified date range.
4. **Departure Occupancy**:
   $$\text{Occupancy Rate} = \frac{\text{seats booked}}{\text{capacity}} \times 100\%$$
5. **Enquiry Conversion Rate**:
   $$\text{Conversion Rate} = \frac{\text{Count of enquiries with status 'CONVERTED'}}{\text{Total enquiries}} \times 100\%$$

All report rows are SQL aggregates in `ReportService`; the frontend only displays the returned
money and counts and never recalculates them from raw records.

---

## 6. Customer Linkage and Core Flow

1. **Registration creates the customer record.** `AuthService.register_customer` calls
   `CustomerService.match_or_find_customer` with the normalized phone and email. A compatible
   existing `Customer` is linked by setting its `user_id`; a same-phone/different-name match is
   returned as a possible match and the new account gets its own `Customer` row, leaving the
   existing record for owner confirmation via `POST /enquiries/{id}/confirm-customer`. This makes
   public enquiries and owner-created bookings visible in the customer's account.
2. **Enquiry to quotation.** Website and manual enquiries use `EnquiryService`. The owner creates
   and explicitly sends/accepts a quotation; totals are server-calculated and a sent quotation is
   versioned on edit.
3. **Booking.** `BookingService.create_booking` is the only booking entry point. It snapshots
   prices, blocks duplicate quotation/enquiry conversion, accepts an `Idempotency-Key` for public
   creation, and reserves seats with one atomic `UPDATE ... WHERE capacity - seats_booked >= n`.
   Zero affected rows means the request fails with 409 instead of overselling.
4. **Payment and confirmation.** A customer submission creates only a `SUBMITTED` ledger row.
   `amount_paid` is the sum of `VERIFIED` rows, and the booking becomes `CONFIRMED` when that sum
   reaches `advance_required`. Owner cash/direct entries are created directly as `VERIFIED`.
5. **Hold expiry.** `PENDING_PAYMENT` holds are checked lazily when availability is calculated or a
   booking is touched, and are released exactly once by `expire_stale_holds` via the CLI or
   `POST /owner/bookings/expire-holds`. No paid scheduler is required.

---

## 7. End-to-End Verification (2026-11-27)

The AGENTS.md §11 walkthrough was executed with the committed
`scripts/acceptance_walkthrough.py` against the running Docker Compose stack after
`docker compose up --build -d`, `docker compose run --rm migrate`, and `seed-owner`.
The script takes `API_BASE_URL`, `OWNER_EMAIL`, and `OWNER_PASSWORD` from the environment and
contains no hardcoded credentials or endpoint. Result: **PASS (40 checks)**. It verified:

- owner login; package creation with image, itinerary, inclusions/exclusions and policies;
  publish; public catalogue/detail and server-calculated `final_price`;
- departure capacity 20; customer registration; website enquiry; owner visibility; quotation
  total, send/accept and printable HTML;
- shared-service booking conversion, price snapshot, seat reservation, duplicate-conversion
  block, enquiry marked `CONVERTED`, and customer account visibility;
- customer payment remains `SUBMITTED` until owner verification, then booking becomes `CONFIRMED`
  with correct `amount_paid`/`balance_due`;
- capacity-1 departure reaches 1/1 and a second booking is rejected; manual phone enquiry follows
  the same flow and cash payment confirms it;
- anonymous owner requests return 401 and customer tokens return 403; overview/reports revenue,
  booking counts, outstanding balance and package popularity deltas match the verified ledger.

Prohibited-content check: no Facebook/WhatsApp, fake metrics, dead buttons, or stub pages were
found in `frontend/src`. The only `mock` references are Vitest test doubles.
