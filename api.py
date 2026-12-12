"""
FastAPI Backend for Katapayadi Raga Engine v5.0
Exposes REST endpoints for decoding Raga names, deriving Personal Sonic Shruti
octaves, synthesizing Carnatic Arohana/Avarohana + Karplus-Strong + Pranayama
Violin Pedal WAV soundscapes, generating Story cards, and verifying HMAC Pro keys.
"""

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from raga_engine import (
    decode_katapayadi,
    get_raga_details,
    compute_personal_sonic_shruti,
    synthesize_soundscape,
    generate_story_card,
    verify_license_key,
)

app = FastAPI(title="Kaṭapayādi Melakarta Raga API", version="2.3.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Content-Disposition"],
)


class LicenseRequest(BaseModel):
    key: str


@app.get("/")
def root():
    return {"service": "Kaṭapayādi Melakarta Raga API", "version": "2.3.0", "status": "ok"}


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
    sonic_shruti = compute_personal_sonic_shruti(raga_num, raw_val)
    return {
        "input": q,
        "katapayadi_breakdown": [{"token": c, "digit": v} for c, v in breakdown],
        "reversed_number": raw_val,
        "raga": raga,
        "personal_sonic_shruti": sonic_shruti,
    }


@app.get("/api/audio")
def stream_raga_audio(
    q: str = Query(..., description="Name or birth date"),
    shruti_mode: str = Query("fixed", pattern="^(fixed|personal)$", description="Fixed pitch or Personal Sonic Shruti"),
    base_hz: float = Query(146.83, ge=50.0, le=880.0, description="Tonic frequency in Hz (used when shruti_mode=fixed)"),
    duration: int = Query(30, ge=5, le=120, description="Duration in seconds"),
    binaural: str = Query(
        "none",
        pattern="^(none|gamma_focus|theta_meditation|white_noise|river|rain|fire)$",
        description="Background ambient soundscape or binaural carrier",
    ),
    mood: str = Query("alapana", pattern="^(alapana|balanced|tillana)$"),
    instrument: str = Query(
        "flute",
        pattern="^(tanpura_only|sitar|veena|flute|santoor|tabla|mridangam|ensemble|symphony)$",
        description="Lead instrument, percussion, or full Carnatic symphony",
    ),
    inst_vol: float = Query(0.85, ge=0.0, le=1.5, description="Instrument / Symphony bus gain"),
    bg_vol: float = Query(0.75, ge=0.0, le=1.5, description="Background / Entrainment bus gain"),
    key: str = Query("", description="Pro license key for binaural modes and extended duration"),
):
    is_pro = verify_license_key(key)
    if binaural in ("gamma_focus", "theta_meditation") and not is_pro:
        raise HTTPException(
            status_code=403,
            detail="Valid Pro license key required for Binaural modes.",
        )
    if duration > 30 and not is_pro:
        raise HTTPException(
            status_code=403,
            detail="Valid Pro license key required for renders longer than 30s.",
        )

    raga_num, breakdown, raw_val = decode_katapayadi(q)
    raga = get_raga_details(raga_num)
    digits = [v for _, v in breakdown if isinstance(v, int)]

    if shruti_mode == "personal":
        sonic = compute_personal_sonic_shruti(raga_num, raw_val)
        effective_hz = sonic["tonic_hz"]
    else:
        effective_hz = base_hz

    wav_io = synthesize_soundscape(
        scale=raga["scale"],
        base_hz=effective_hz,
        duration_sec=duration,
        binaural_mode=binaural,
        mood=mood,
        instrument=instrument,
        inst_vol=inst_vol,
        bg_vol=bg_vol,
        katapayadi_digits=digits,
        seed=raw_val,
    )
    headers = {
        "Content-Disposition": f'attachment; filename="raga-{raga_num}-{raga["name"].lower()}-{instrument}.wav"'
    }
    return StreamingResponse(wav_io, media_type="audio/wav", headers=headers)


@app.get("/api/card")
def get_raga_story_card(
    q: str = Query(..., description="Name or birth date"),
    key: str = Query("", description="Optional Pro license key to remove watermark"),
):
    is_pro = verify_license_key(key)
    raga_num, breakdown, raw_val = decode_katapayadi(q)
    raga = get_raga_details(raga_num)
    png_io = generate_story_card(q, raga, breakdown, raw_val, is_pro=is_pro)
    headers = {
        "Content-Disposition": f'attachment; filename="raga-{raga_num}-{raga["name"].lower()}.png"'
    }
    return StreamingResponse(png_io, media_type="image/png", headers=headers)
