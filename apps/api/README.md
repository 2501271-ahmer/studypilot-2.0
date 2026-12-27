# StudyPilot 2.0 — FastAPI Modular Monolith (`apps/api`)

## Quick Start (Local Dev)
```powershell
cd "d:\StudyPilot Final\apps\api"
copy .env.example .env
python -m pip install -r requirements.txt
python scripts/migrate_v1_csv.py
python -m uvicorn app.main:app --reload --port 8000
```
API docs: `http://localhost:8000/docs`
