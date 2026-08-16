from fastapi import FastAPI, HTTPException
from starlette.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import requests

app = FastAPI(title="NEXUS Traffic Intelligence API", version="2.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

NOMINATIM = "https://nominatim.openstreetmap.org/search"
OSRM = "https://router.project-osrm.org/route/v1/driving"

class RouteRequest(BaseModel):
    source: str
    destination: str
    hour: int = Field(8, ge=0, le=23)
    vehicle_count: int = Field(1200, ge=0)
    rainfall: float = Field(0, ge=0)
    temperature: float = Field(30, ge=-20, le=60)
    incident: bool = False

def geocode(q):
    r = requests.get(
        NOMINATIM,
        params={"q": q, "format": "jsonv2", "limit": 1},
        headers={"User-Agent": "NEXUS-Traffic-Intelligence/2.0 student-project"},
        timeout=12
    )
    r.raise_for_status()
    d = r.json()
    if not d:
        raise HTTPException(404, f"Location not found: {q}")
    return float(d[0]["lat"]), float(d[0]["lon"]), d[0].get("display_name", q)

def get_routes(a, b):
    url = f"{OSRM}/{a[1]},{a[0]};{b[1]},{b[0]}"
    r = requests.get(url, params={"overview":"full","geometries":"geojson","alternatives":"true"}, timeout=15)
    r.raise_for_status()
    data = r.json()
    if data.get("code") != "Ok" or not data.get("routes"):
        raise HTTPException(400, "No driving route found.")
    return data["routes"]

def predict(hour, vehicles, rain, incident, distance):
    rush = 1 if hour in [7,8,9,17,18,19,20] else 0.45 if hour in [10,11,12,16] else 0.25
    load = min(1.25, vehicles / 2200)
    score = 0.18 + 0.38*load + 0.25*rush + min(0.35, rain/40) + (0.30 if incident else 0) + min(0.08, distance/300)
    score = max(0.02, min(0.98, score))
    level = "SEVERE" if score >= .78 else "HIGH" if score >= .58 else "MEDIUM" if score >= .38 else "LOW"
    speed = {"LOW":48, "MEDIUM":36, "HIGH":25, "SEVERE":15}[level]
    multiplier = {"LOW":1, "MEDIUM":1.18, "HIGH":1.45, "SEVERE":1.85}[level]
    return score, level, speed, multiplier

@app.get("/api/health")
def health():
    return {"status":"ok", "service":"NEXUS Traffic Intelligence"}

@app.post("/api/analyze")
def analyze(x: RouteRequest):
    a, b = geocode(x.source), geocode(x.destination)
    results = []
    for i, route in enumerate(get_routes(a, b)[:3]):
        km = route["distance"] / 1000
        base = route["duration"] / 60
        score, level, speed, multiplier = predict(x.hour, x.vehicle_count, x.rainfall, x.incident, km)
        results.append({
            "id": i+1,
            "distance_km": round(km,1),
            "base_duration_min": round(base,1),
            "eta_min": round(base*multiplier),
            "traffic_score": round(score*100),
            "traffic_level": level,
            "avg_speed_kmh": speed,
            "geometry": route["geometry"]
        })
    results.sort(key=lambda z: z["eta_min"])
    return {
        "source":{"lat":a[0],"lon":a[1],"name":a[2]},
        "destination":{"lat":b[0],"lon":b[1],"name":b[2]},
        "routes":results,
        "recommendation":results[0]
    }

# --- Serve frontend static files in production ---
import os
from starlette.staticfiles import StaticFiles
from starlette.responses import FileResponse

static_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
if os.path.isdir(static_dir):
    assets_dir = os.path.join(static_dir, "assets")
    if os.path.isdir(assets_dir):
        app.mount("/assets", StaticFiles(directory=assets_dir), name="static-assets")

    @app.get("/{full_path:path}")
    async def serve_frontend(full_path: str):
        file_path = os.path.join(static_dir, full_path)
        if full_path and os.path.isfile(file_path):
            return FileResponse(file_path)
        return FileResponse(os.path.join(static_dir, "index.html"))
