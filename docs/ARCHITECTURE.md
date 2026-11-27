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

## 4. API Endpoint Plan

### 4.1 Public Endpoints (`/api/v1/public`)
- `GET /packages`: List published tour packages (filterable by destination, price, duration).
- `GET /packages/{slug}`: Get full package details (itinerary, inclusions, exclusions, gallery, open departures).
- `POST /enquiries`: Submit enquiry from website (source=WEBSITE).
- `GET /agency/info`: Public agency details, contact, and payment instructions.

### 4.2 Customer Endpoints (`/api/v1/customer`)
- `POST /auth/register`: Register new customer account.
- `POST /auth/login`: Log in (sets access token & refresh cookie).
- `POST /auth/logout`: Invalidate session.
- `POST /auth/refresh`: Refresh access token.
- `GET /me`: Current customer profile.
- `PUT /me`: Update profile (name, phone).
- `POST /bookings`: Create booking (supports Idempotency-Key header).
- `GET /bookings`: List customer bookings.
- `GET /bookings/{id}`: Detailed booking view with payment history.
- `POST /bookings/{id}/payments`: Submit payment proof (creates SUBMITTED payment).

### 4.3 Owner Endpoints (`/api/v1/owner`) — Requires `OWNER` Role
- `GET /overview`: Dashboard KPI aggregates (new enquiries, follow-ups, pending payments, revenue).
- `GET /reports`: Detailed metrics (revenue, outstanding, package popularity, occupancy).
- **Agency Settings**:
  - `GET /settings`: Read agency profile & payment instructions.
  - `PUT /settings`: Update agency details.
- **Packages**:
  - `GET /packages`: List all packages (including DRAFT, ARCHIVED).
  - `POST /packages`: Create package.
  - `GET /packages/{id}`: Package detail for editing.
  - `PUT /packages/{id}`: Update package.
  - `POST /packages/{id}/publish`: Validate and publish package.
  - `POST /packages/{id}/images`: Upload package image.
  - `DELETE /packages/{id}/images/{image_id}`: Remove package image.
- **Departures**:
  - `GET /departures`: List departures.
  - `POST /departures`: Create departure.
  - `PUT /departures/{id}`: Update departure (capacity, dates, price override).
  - `POST /departures/{id}/status`: Change status (OPEN, CLOSED, CANCELLED).
- **Enquiries**:
  - `GET /enquiries`: List enquiries with search and filters.
  - `POST /enquiries`: Manual enquiry entry (PHONE, WALK_IN, etc.).
  - `GET /enquiries/{id}`: Enquiry details and notes history.
  - `PATCH /enquiries/{id}/status`: Transition status.
  - `POST /enquiries/{id}/notes`: Add note.
- **Customers**:
  - `GET /customers`: List customers with search.
  - `GET /customers/{id}`: Customer profile with booking and enquiry history.
- **Quotations**:
  - `POST /quotations`: Create quotation for enquiry.
  - `GET /quotations/{id}`: Quotation details.
  - `POST /quotations/{id}/send`: Mark quotation as sent.
  - `POST /quotations/{id}/accept`: Mark quotation as accepted.
  - `GET /quotations/{id}/printable`: Printable HTML view.
- **Bookings**:
  - `GET /bookings`: List bookings (filterable by status, date, departure).
  - `POST /bookings`: Manual booking creation or quotation conversion.
  - `GET /bookings/{id}`: Booking details with full event log.
  - `POST /bookings/{id}/cancel`: Cancel booking and release seats.
- **Payments**:
  - `GET /payments`: Payments queue and ledger.
  - `POST /payments/manual`: Record cash or direct bank payment as VERIFIED.
  - `POST /payments/{id}/verify`: Verify customer submitted payment.
  - `POST /payments/{id}/reject`: Reject payment with reason.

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
