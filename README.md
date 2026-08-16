# NEXUS Traffic Intelligence — React + FastAPI

## Backend
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m uvicorn main:app --reload --port 8000

API: http://127.0.0.1:8000
Docs: http://127.0.0.1:8000/docs

## Frontend (second terminal)
cd frontend
npm install
npm run dev

Open the Vite URL, normally http://localhost:5173

## Working features
- React corporate frontend
- User-entered locations are geocoded
- Real road distance and route geometry
- Alternative route comparison when available
- Traffic risk and ETA react to time, vehicles, rainfall and incidents
- Leaflet map displays returned road routes
- Backend/frontend are separated for deployment

## Production note
Public Nominatim and OSRM services are suitable for responsible prototypes. For production, use a managed provider or self-hosted services, add caching and rate limiting. The current traffic prediction is an explainable prototype scoring engine; replace `predict()` with the trained ML model for the final internship version.
