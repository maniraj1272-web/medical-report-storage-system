# Deploy the Exact Next.js Website (Vercel + Render)

This gives you the **exact pixel-for-pixel Next.js React site** (all 30 pages, dark mode, large text, high contrast, Recharts, EN/HI/TE) live on the public internet!

## Step 1 — Deploy Backend API + PostgreSQL on Render (~2 min)
1. Open https://dashboard.render.com and sign in with GitHub (`maniraj1272-web`).
2. Click **New → Blueprint** and select **`maniraj1272-web/medical-report-storage-system`**.
3. Render automatically reads `render.yaml` and creates:
   - **`medibridge-db`** (PostgreSQL)
   - **`medical-report-storage-api`** (FastAPI backend, auto-seeded with synthetic demo accounts, auto-generated secret keys)
4. Click **Apply**. Once live, copy your backend URL, e.g.:
   `https://medical-report-storage-api.onrender.com`
   *(Note: if `DATABASE_URL` starts with `postgres://`, change scheme to `postgresql+psycopg://` if SQLAlchemy requests it.)*

## Step 2 — Deploy Exact Next.js Frontend on Vercel (~1 min)
1. Open https://vercel.com/new and sign in with GitHub (`maniraj1272-web`).
2. Import **`maniraj1272-web/medical-report-storage-system`**.
3. Set **Root Directory** to **`apps/web`** (very important!).
4. Under **Environment Variables**, add:
   - `INTERNAL_API_ORIGIN` = `https://medical-report-storage-api.onrender.com` *(your Render URL, no trailing slash)*
   - `NEXT_PUBLIC_API_URL` = `/api/v1`
5. Click **Deploy!**

## Step 3 — Update Allowed Origins on Render
Back in Render → `medical-report-storage-api` → **Environment**:
- Update `ALLOWED_ORIGINS` to your live Vercel URL (e.g. `https://medical-report-storage-system.vercel.app`).

> **Note:** Render's free tier sleeps after inactivity (~30s wake-up) and uses ephemeral disk for local uploaded files. For real patient data, follow [PRODUCTION_READINESS.md](PRODUCTION_READINESS.md) (paid persistent S3/R2 bucket, ClamAV, `APP_ENV=production`, `DEMO_MODE=false`, legal/clinical reviews).
