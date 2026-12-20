# Start MediBridge FastAPI backend locally (zero-Docker SQLite mode)
Set-Location "$PSScriptRoot\..\services\api"
python scripts/seed_dev_data.py
python -m uvicorn app.main:app --reload --port 8000
