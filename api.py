import hashlib
import hmac
import io
import os
from typing import Optional

from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from PIL import Image, ImageDraw, ImageFont
from pydantic import BaseModel, Field

from raga_engine import (
    CHAKRAS,
    MELAKARTAS,
    compute_katapayadi_raga,
    get_raga_details,
    synthesize_raga_wav,
)

app = FastAPI(
    title="Katapayadi Melakarta Raga API",
    version="2.1.0",
    description="Deterministic Indic Katapayadi raga mapper, expressive stereo WAV synthesizer, and Story Card generator.",
)

allowed_origins_env = os.environ.get("ALLOWED_ORIGINS", "*")
allowed_origins = ["*"] if allowed_origins_env.strip() == "*" else [
    origin.strip() for origin in allowed_origins_env.split(",") if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def verify_pro_license(license_key: Optional[str]) -> bool:
    """Stateless HMAC-SHA256 verification matching mint_key.py."""
    if not license_key:
        return False
    secret = os.environ.get("PRO_LICENSE_SECRET", "")
    if not secret:
        return False

    parts = license_key.strip().split("-")
    if len(parts) != 4 or parts[0] != "KATA":
        return False

    payload = f"{parts[0]}-{parts[1]}-{parts[2]}".encode("utf-8")
    expected_sig = hmac.new(
        secret.encode("utf-8"),
        payload,
        hashlib.sha256,
    ).hexdigest()[:12].upper()

    return hmac.compare_digest(parts[3].upper(), expected_sig)


class SynthesizeRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=120, description="Name or YYYY-MM-DD birth date")
    tonic_hz: float = Field(default=146.83, ge=80.0, le=440.0, description="Sa tonic frequency in Hz")
    duration_sec: int = Field(default=15, ge=5, le=90, description="Audio duration in seconds")
    binaural_mode: str = Field(default="gamma", description="gamma (40 Hz), theta (6 Hz), or none")
    mood: Literal["alapana", "tala", "tillana"] = "tala" 

class StoryCardRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=120)
    tonic_hz: float = Field(default=146.83, ge=80.0, le=440.0)
    duration_sec: Optional[int] = Field(default=15)
    binaural_mode: Optional[str] = Field(default="gamma")


def _load_font(size: int, bold: bool = False):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size=size)
            except Exception:
                pass
    return ImageFont.load_default()


def _render_story_card_png(raga_info: dict, tonic_hz: float, is_pro: bool) -> bytes:
    width, height = 1080, 1920
    img = Image.new("RGB", (width, height), color=(12, 14, 20))
    draw = ImageDraw.Draw(img)

    # Subtle vertical gradient
    for y in range(height):
        ratio = y / height
        r = int(22 * (1 - ratio) + 10 * ratio)
        g = int(28 * (1 - ratio) + 12 * ratio)
        b = int(46 * (1 - ratio) + 18 * ratio)
        draw.line([(0, y), (width, y)], fill=(r, g, b))

    gold = (229, 184, 75)
    accent = (56, 189, 248)
    white = (241, 245, 249)
    muted = (148, 163, 184)
    card_bg = (21, 25, 36)
    border = (48, 56, 78)

    # Outer & inner decorative frames
    draw.rounded_rectangle([(60, 80), (width - 60, height - 80)], radius=36, outline=gold, width=3)
    draw.rounded_rectangle([(100, 340), (width - 100, 1480)], radius=28, fill=card_bg, outline=border, width=2)

    # Sacred geometric mandala rings around raga number
    cx, cy = width // 2, 620
    for radius, col in [(155, border), (125, gold), (95, accent)]:
        draw.ellipse([(cx - radius, cy - radius), (cx + radius, cy + radius)], outline=col, width=3)

    font_header = _load_font(34, bold=True)
    font_chakra = _load_font(32, bold=True)
    font_num = _load_font(68, bold=True)
    font_raga = _load_font(64, bold=True)
    font_swara = _load_font(42, bold=True)
    font_body = _load_font(32, bold=False)
    font_small = _load_font(26, bold=False)

    draw.text((width // 2, 180), "KATAPAYADI MELAKARTA SOUNDSCAPE", fill=gold, font=font_header, anchor="mm")
    draw.text((width // 2, 235), f"Shruti Sa: {tonic_hz:.2f} Hz", fill=muted, font=font_small, anchor="mm")

    draw.text((cx, cy), f"#{raga_info['number']}", fill=gold, font=font_num, anchor="mm")

    chakra_text = f"CHAKRA {raga_info['chakra_number']}  •  {raga_info['chakra_name'].upper()}"
    draw.text((width // 2, 845), chakra_text, fill=accent, font=font_chakra, anchor="mm")

    draw.text((width // 2, 935), raga_info["name"], fill=white, font=font_raga, anchor="mm")
    draw.text((width // 2, 1035), raga_info["swara_text"], fill=gold, font=font_swara, anchor="mm")

    # Input & Katapayadi breakdown summary
    raw_input = str(raga_info.get("input", ""))[:32]
    draw.text((width // 2, 1170), f"Seed Input: {raw_input}", fill=white, font=font_body, anchor="mm")

    breakdown = str(raga_info.get("breakdown_text", ""))
    if len(breakdown) > 46:
        breakdown = breakdown[:43] + "..."
    draw.text((width // 2, 1230), breakdown, fill=muted, font=font_small, anchor="mm")

    madhyama_label = "Prati Madhyama (M2)" if raga_info["number"] > 36 else "Suddha Madhyama (M1)"
    draw.text((width // 2, 1340), madhyama_label, fill=accent, font=font_small, anchor="mm")

    if not is_pro:
        draw.text(
            (width // 2, height - 150),
            "katapayadi-raga.vbow2nath.workers.dev",
            fill=muted,
            font=font_small,
            anchor="mm",
        )
    else:
        draw.text(
            (width // 2, height - 150),
            "PRO STUDIO EDITION",
            fill=gold,
            font=font_small,
            anchor="mm",
        )

    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


@app.get("/")
def root_health():
    return {
        "status": "ok",
        "service": "Katapayadi Melakarta Raga API",
        "version": "2.1.0",
        "endpoints": ["/api/melakarta/{raga_id}", "/api/synthesize", "/api/story-card"],
    }


@app.get("/api/melakarta/{raga_id}")
def get_melakarta(raga_id: int):
    if raga_id < 1 or raga_id > 72:
        raise HTTPException(status_code=404, detail="Melakarta raga_id must be between 1 and 72.")
    return get_raga_details(raga_id)


@app.post("/api/synthesize")
def synthesize_endpoint(
    payload: SynthesizeRequest,
    x_license_key: Optional[str] = Header(default=None, alias="X-License-Key"),
):
    is_pro = verify_pro_license(x_license_key)
    max_duration = 60 if is_pro else 15
    effective_duration = min(payload.duration_sec, max_duration)

    mode = (payload.binaural_mode or "gamma").strip().lower()
    if mode not in {"gamma", "theta", "none"}:
        raise HTTPException(status_code=400, detail="binaural_mode must be 'gamma', 'theta', or 'none'.")

    raga_info = compute_katapayadi_raga(payload.text)
    wav_bytes = synthesize_raga_wav(
        text=payload.text,
        tonic_hz=payload.tonic_hz,
        duration_sec=effective_duration,
        binaural_mode=mode,
        mood=payload.mood,
    )

    safe_name = raga_info["name"].lower().replace(" ", "-")
    headers = {
        "Content-Disposition": f'attachment; filename="raga-{raga_info["number"]}-{safe_name}.wav"',
        "X-Melakarta-Number": str(raga_info["number"]),
        "X-Melakarta-Name": raga_info["name"],
        "X-Pro-Tier": "true" if is_pro else "false",
    }
    return Response(content=wav_bytes, media_type="audio/wav", headers=headers)


@app.post("/api/story-card")
def story_card_endpoint(
    payload: StoryCardRequest,
    x_license_key: Optional[str] = Header(default=None, alias="X-License-Key"),
):
    is_pro = verify_pro_license(x_license_key)
    raga_info = compute_katapayadi_raga(payload.text)
    png_bytes = _render_story_card_png(raga_info, tonic_hz=payload.tonic_hz, is_pro=is_pro)

    safe_name = raga_info["name"].lower().replace(" ", "-")
    headers = {
        "Content-Disposition": f'attachment; filename="story-card-{raga_info["number"]}-{safe_name}.png"',
        "X-Melakarta-Number": str(raga_info["number"]),
        "X-Melakarta-Name": raga_info["name"],
    }
    return Response(content=png_bytes, media_type="image/png", headers=headers)
