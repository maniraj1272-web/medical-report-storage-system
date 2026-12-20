# Deploying to Streamlit Community Cloud (Free)

Your repository is now ready for one-click deployment on **Streamlit Community Cloud**!

## Files Configured
- Entry point: `streamlit_app.py` (auto-initializes and seeds synthetic demo data on first boot)
- Dependencies: `requirements.txt` (root)
- Theme & upload limits: `.streamlit/config.toml`

## 3-Step Public Deployment
1. **Push this folder to a GitHub repository:**
   ```bash
   cd C:\Users\india\.gemini\antigravity\scratch\medibridge
   git init
   git add .
   git commit -m "Medical Report Storage System with Streamlit deployment"
   git branch -M main
   git remote add origin https://github.com/<your-username>/<your-repo>.git
   git push -u origin main
   ```
   *(Double-check `.gitignore` excludes `.env`, `.env.production`, `*.db`, and `private_storage/`.)*

2. **Deploy on Streamlit Community Cloud:**
   - Open https://share.streamlit.io and sign in with GitHub.
   - Click **Create app** → choose your repo, branch `main`, and Main file path `streamlit_app.py`.
   - Click **Deploy**.

3. **Optional Secrets (App Settings → Secrets):**
   - For persistent PostgreSQL instead of ephemeral container SQLite, add:
     ```toml
     DATABASE_URL = "postgresql+psycopg://user:password@host:5432/dbname"
     JWT_SECRET_KEY = "<long-random-secret>"
     JWT_REFRESH_SECRET_KEY = "<different-long-random-secret>"
     FIELD_ENCRYPTION_KEY = "<fernet-key>"
     ```
   - **Important:** Only use **synthetic demo data** on Streamlit Community Cloud unless backed by managed encrypted PostgreSQL, S3/KMS, ClamAV, and formal compliance reviews.
