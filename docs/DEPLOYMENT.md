# MediBridge — User Guide, Deployment, Testing & Contributing

## 1. Running Locally (Zero-Docker)
1. **API Server:**
   ```bash
   cd services/api
   pip install -r requirements.txt
   python scripts/seed_dev_data.py
   uvicorn app.main:app --reload --port 8000
   ```
2. **Web App:**
   ```bash
   cd apps/web
   npm install
   npm run dev
   ```
3. **Mobile App (Expo):**
   ```bash
   cd apps/mobile
   npm install
   npx expo start
   ```

## 2. Running Full Stack with Docker Compose
```bash
cp .env.example .env
docker compose up --build
```
Access Web (`:3000`), API Docs (`:8000/api/docs`), MinIO (`:9001`), Prometheus (`:9090`), Grafana (`:3001`), Nginx (`:8080`).

## 3. Running Automated Tests
```bash
python -m pytest tests/backend/test_medibridge_e2e.py -v
```

## 4. Database Backup & Restore
- Backup: `DATABASE_URL=postgresql://... ./scripts/backup_db.sh`
- Restore: `gunzip -c backups/medibridge_YYYYMMDD.sql.gz | psql "$DATABASE_URL"`

## 5. Contributing
- Never commit secrets, `.env` files, or real patient data.
- Ensure every new clinical endpoint invokes `require_patient_access`.
- Add Pytest regression tests covering unauthorized access attempts.
