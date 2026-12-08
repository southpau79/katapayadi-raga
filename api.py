"""
FastAPI Backend for Katapayadi Raga Engine v3
Exposes REST endpoints for decoding Raga names, listing all 72 Melakartas,
and serving the single-page frontend.
"""

from pathlib import Path
from typing import Optional
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

# Import engine from raga-engine.py dynamically or standard module
import importlib.util

ENGINE_PATH = Path(__file__).parent / "raga-engine.py"
spec = importlib.util.spec_from_file_location("raga_engine", ENGINE_PATH)
raga_engine = importlib.util.module_from_spec(spec)
spec.loader.exec_module(raga_engine)

app = FastAPI(
    title="Katapayadi Raga Engine API",
    description="Carnatic 72 Melakarta Raga decoder & synthesizer API using Katapayadi Sankhya.",
    version="3.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class DecodeRequest(BaseModel):
    query: str
    base_sa_hz: Optional[float] = 261.63


@app.get("/", response_class=HTMLResponse)
async def serve_ui():
    index_file = Path(__file__).parent / "index.html"
    if index_file.exists():
        return index_file.read_text(encoding="utf-8")
    return "<h1>Katapayadi Raga Engine v3</h1><p>Place index.html in the same directory.</p>"


@app.get("/api/health")
async def health_check():
    return {"status": "ok", "version": "3.0.0", "melakarta_count": 72}


@app.get("/api/melakartas")
async def get_all_melakartas():
    return {"melakartas": raga_engine.list_all_melakartas()}


@app.get("/api/decode")
async def decode_raga_get(
    q: str = Query(..., description="Raga name (e.g., Mayamalavagowla, Kalyani) or number (1-72)"),
    sa: float = Query(261.63, ge=100.0, le=880.0, description="Base Shadja (Sa) frequency in Hz")
):
    try:
        return raga_engine.compute_melakarta(q, base_sa_hz=sa)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/decode")
async def decode_raga_post(payload: DecodeRequest):
    try:
        return raga_engine.compute_melakarta(payload.query, base_sa_hz=payload.base_sa_hz or 261.63)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("api:app", host="0.0.0.0", port=8000, reload=True)
