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

- **Backend tests**:
  ```bash
  docker compose run --rm backend pytest
  ```
- **Frontend tests & type checking**:
  ```bash
  docker compose run --rm frontend npm run typecheck
  docker compose run --rm frontend npm test
  ```
