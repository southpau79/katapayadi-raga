"""
FastAPI Backend for Katapayadi Raga Engine v6.8
Exposes REST endpoints for decoding Raga names, full Aksara/Varnamala syllable decomposition,
Vedic Svara (Udatta, Anudatta, Svarita) pitch-accent contour analysis, fetching random sacred verses
(Rigveda Samhita, Bhagavad Gita, Upanishads), Sensible Sanskrit Passage Reverse Katapayadi generation
(Sankhya -> Multi-Clause Rhetorical Sanskrit Passages), analyzing Chandas prosodic Tala, identifying
mathematical constants and OEIS integer sequences (via mpmath & OEIS JSON API), deriving Personal
Sonic Shruti octaves, synthesizing warm acoustic Carnatic WAV soundscapes (including Nadaswaram &
continuous Violin Sa sustain), generating Story cards, and verifying HMAC Pro keys.
"""

from functools import lru_cache
import httpx
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from raga_engine import (
    decode_katapayadi,
    decompose_katapayadi_tokens,
    generate_reverse_katapayadi,
    fetch_random_sacred_verse,
    analyze_chandas_tala,
    analyze_vedic_svara_contour,
    get_raga_details,
    compute_personal_sonic_shruti,
    identify_mathematical_patterns,
    synthesize_soundscape,
    generate_story_card,
    verify_license_key,
)

app = FastAPI(title="Kaṭapayādi Melakarta Raga API", version="2.9.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Content-Disposition"],
)


class LicenseRequest(BaseModel):
    key: str


@lru_cache(maxsize=256)
def _query_oeis_cached(oeis_query: str) -> list:
    """Queries the free OEIS JSON search endpoint with local caching."""
    if not oeis_query:
        return []
    try:
        url = f"https://oeis.org/search?fmt=json&q={oeis_query}"
        with httpx.Client(timeout=4.5, headers={"User-Agent": "KatapayadiRagaEngine/2.9"}) as client:
            resp = client.get(url)
            if resp.status_code != 200:
                return []
            payload = resp.json()
            results = payload.get("results") if isinstance(payload, dict) else payload
            if not results or not isinstance(results, list):
                return []
            formatted = []
            for item in results[:3]:
                seq_num = item.get("number")
                seq_id = f"A{int(seq_num):06d}" if isinstance(seq_num, int) else str(seq_num)
                formatted.append({
                    "id": seq_id,
                    "name": item.get("name", ""),
                    "url": f"https://oeis.org/{seq_id}",
                })
            return formatted
    except Exception:
        return []


@app.get("/")
def root():
    return {"service": "Kaṭapayādi Melakarta Raga API", "version": "2.9.0", "status": "ok"}


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.post("/api/verify")
def verify_license(body: LicenseRequest):
    is_valid = verify_license_key(body.key)
    return {"valid": is_valid, "tier": "pro" if is_valid else "free"}


@app.get("/api/random-verse")
def get_random_sacred_verse(
    corpus: str = Query(
        "any",
        pattern="^(any|rigveda|gita|curated)$",
        description="Sacred corpus source: any, rigveda (accented), gita, or curated",
    ),
):
    return fetch_random_sacred_verse(corpus)


@app.get("/api/raga")
def get_raga_metadata(q: str = Query(..., max_length=2000, description="Name, verse, Vedic mantra, or birth date")):
    raga_num, breakdown, raw_val, reversed_str = decode_katapayadi(q)
    aksara_tokens = decompose_katapayadi_tokens(q)
    raga = get_raga_details(raga_num)
    sonic_shruti = compute_personal_sonic_shruti(raga_num, raw_val)
    patterns = identify_mathematical_patterns(reversed_str)
    chandas_tala = analyze_chandas_tala(q)
    vedic_svara = analyze_vedic_svara_contour(q)
    return {
        "input": q,
        "katapayadi_breakdown": [{"token": c, "digit": v} for c, v in breakdown],
        "aksara_decomposition": aksara_tokens,
        "reversed_digits": reversed_str,
        "digit_count": len(reversed_str),
        "raga": raga,
        "personal_sonic_shruti": sonic_shruti,
        "chandas_tala": chandas_tala,
        "vedic_svara": vedic_svara,
        "patterns": patterns,
    }


@app.get("/api/reverse")
def get_reverse_katapayadi(
    target: str = Query("20101979", max_length=30, description="Target Melakarta Raga number (1-72) or custom integer"),
):
    return generate_reverse_katapayadi(target)


@app.get("/api/pattern")
def get_pattern_analysis(q: str = Query(..., max_length=2000, description="Name, verse, or numeric string")):
    raga_num, _, _, reversed_str = decode_katapayadi(q)
    patterns = identify_mathematical_patterns(reversed_str)
    oeis_hits = _query_oeis_cached(patterns["oeis_query"])
    return {
        "raga_number": raga_num,
        "reversed_digits": reversed_str,
        "digit_count": len(reversed_str),
        "exact_matches": patterns["exact_matches"],
        "constant_substrings": patterns["constant_substrings"],
        "properties": patterns["properties"],
        "oeis_results": oeis_hits,
    }


@app.get("/api/audio")
def stream_raga_audio(
    q: str = Query(..., max_length=2000, description="Name, verse, Vedic mantra, or birth date"),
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
        pattern="^(tanpura_only|sitar|veena|flute|santoor|nadaswaram|tabla|mridangam|ensemble|symphony)$",
        description="Lead instrument, Nadaswaram, percussion, or full Carnatic symphony",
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

    raga_num, breakdown, raw_val, _ = decode_katapayadi(q)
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
        user_text=q,
        seed=raw_val,
    )
    headers = {
        "Content-Disposition": f'attachment; filename="raga-{raga_num}-{raga["name"].lower()}-{instrument}.wav"'
    }
    return StreamingResponse(wav_io, media_type="audio/wav", headers=headers)


@app.get("/api/card")
def get_raga_story_card(
    q: str = Query(..., max_length=2000, description="Name, verse, Vedic mantra, or birth date"),
    key: str = Query("", description="Optional Pro license key to remove watermark"),
):
    is_pro = verify_license_key(key)
    raga_num, breakdown, raw_val, _ = decode_katapayadi(q)
    raga = get_raga_details(raga_num)
    png_io = generate_story_card(q, raga, breakdown, raw_val, is_pro=is_pro)
    headers = {
        "Content-Disposition": f'attachment; filename="raga-{raga_num}-{raga["name"].lower()}.png"'
    }
    return StreamingResponse(png_io, media_type="image/png", headers=headers)
