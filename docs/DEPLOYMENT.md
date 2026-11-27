# Deployment Guide — GhuraGhuri Travel Desk

This guide covers production deployment on **Render** (Backend Docker Service), **Vercel** (Frontend Static SPA), and **Neon** (PostgreSQL and Object Storage).

---

## 1. Neon Database Setup

1. **Database Branches**:
   - Maintain a `dev` branch for local development and testing.
   - Maintain a dedicated `main` / `production` branch for production data.
2. **Environment Variables**:
   - `DATABASE_URL`: Connection pooler endpoint (`sslmode=require`).
   - `DATABASE_URL_UNPOOLED`: Direct compute endpoint (used for running Alembic migrations).
3. **Neon Object Storage (Beta)**:
   - Ensure an `uploads` private bucket is declared in `neon.ts`.
   - Obtain AWS-compatible credentials from Neon project settings (`AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_ENDPOINT_URL_S3`, `AWS_REGION`).

---

## 2. Backend Deployment on Render

1. **Service Type**: Web Service (Docker).
2. **Repository & Root Directory**: Connect GitHub repo, set root directory to `backend`.
3. **Docker Build Target**: `prod`.
4. **Environment Variables**:
   - `APP_ENV=production`
   - `PORT=8000` (or leave default assigned by Render)
   - `DATABASE_URL`: Production Neon pooled URL.
   - `DATABASE_URL_UNPOOLED`: Production Neon direct URL.
   - `JWT_SECRET`: Generate a strong 64-character random string.
   - `JWT_ACCESS_MINUTES=15`
   - `JWT_REFRESH_DAYS=14`
   - `CORS_ORIGINS`: Comma-separated list of your Vercel domains (e.g., `https://ghuraghuri.vercel.app`).
   - `COOKIE_SECURE=true`
   - `STORAGE_PROVIDER=neon`
   - `AWS_ACCESS_KEY_ID`: Neon S3 access key.
   - `AWS_SECRET_ACCESS_KEY`: Neon S3 secret key.
   - `AWS_ENDPOINT_URL_S3`: Neon S3 endpoint URL.
   - `AWS_REGION`: Neon S3 region.
   - `BUCKET_NAME=uploads`
   - `PAYMENT_HOLD_MINUTES=60`
5. **Database Migrations on Render**:
   - Run Alembic migration as a Release Command or via Render one-off job:
     ```bash
     alembic upgrade head
     ```
6. **Seed Owner**:
   - Set `OWNER_EMAIL` and a strong `OWNER_PASSWORD`.
   - Run one-off command:
     ```bash
     python -m app.cli seed-owner
     ```
7. **Payment Hold Expiry Cron**:
   - Preferred: run `python -m app.cli expire-holds` on a schedule (Render one-off job or any external cron). It uses the configured agency and releases stale holds exactly once.
   - HTTP alternative: `POST /api/v1/owner/bookings/expire-holds` with an owner Bearer token from `POST /api/v1/auth/login`. There is no separate secret header, and access tokens expire after 15 minutes, so the CLI is the simpler unattended option.

---

## 3. Frontend Deployment on Vercel

1. **Framework Preset**: Vite.
2. **Root Directory**: `frontend`.
3. **Build Command**: `npm run build`.
4. **Output Directory**: `dist`.
5. **Environment Variables**:
   - `VITE_API_BASE_URL`: URL of the deployed Render backend (e.g., `https://ghuraghuri-api.onrender.com`).
6. **SPA Routing**:
   - A `vercel.json` rewrite rule ensures all routes resolve to `index.html`:
   ```json
   {
     "rewrites": [{ "source": "/(.*)", "destination": "/index.html" }]
   }
   ```
