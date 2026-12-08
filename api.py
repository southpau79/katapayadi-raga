from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from raga_engine import (
    decode_katapayadi,
    get_raga_details,
    synthesize_soundscape,
    generate_story_card,
    verify_license_key,
)

app = FastAPI(title="Kaṭapayādi Melakarta Raga API", version="1.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

class LicenseRequest(BaseModel):
    key: str

@app.get("/health")
def health_check():
    return {"status": "ok"}

@app.post("/api/verify")
def verify_license(body: LicenseRequest):
    is_valid = verify_license_key(body.key)
    return {"valid": is_valid, "tier": "pro" if is_valid else "free"}

@app.get("/api/raga")
def get_raga_metadata(q: str = Query(..., description="Name or birth date")):
    raga_num, breakdown, raw_val = decode_katapayadi(q)
    raga = get_raga_details(raga_num)
    return {
        "input": q,
        "katapayadi_breakdown": [{"token": c, "digit": v} for c, v in breakdown],
        "reversed_number": raw_val,
        "raga": raga,
    }

@app.get("/api/audio")
def stream_raga_audio(
    q: str = Query(..., description="Name or birth date"),
    base_hz: float = Query(146.83, description="Tonic frequency in Hz"),
    duration: int = Query(30, ge=5, le=120, description="Duration in seconds"),
    binaural: str = Query("none", pattern="^(none|gamma_focus|theta_meditation)$"),
    key: str = Query("", description="Pro license key for binaural modes"),
):
    if binaural != "none" and not verify_license_key(key):
        raise HTTPException(status_code=403, detail="Valid Pro license key required for Binaural modes.")
    raga_num, _, raw_val = decode_katapayadi(q)
    raga = get_raga_details(raga_num)
    wav_io = synthesize_soundscape(
        scale=raga["scale"],
        base_hz=base_hz,
        duration_sec=duration,
        binaural_mode=binaural,
        seed=raw_val,
    )
    return StreamingResponse(wav_io, media_type="audio/wav")

@app.get("/api/card")
def get_raga_story_card(q: str = Query(..., description="Name or birth date")):
    raga_num, breakdown, raw_val = decode_katapayadi(q)
    raga = get_raga_details(raga_num)
    png_io = generate_story_card(q, raga, breakdown, raw_val)
    return StreamingResponse(png_io, media_type="image/png")
