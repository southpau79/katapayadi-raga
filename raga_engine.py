"""
Katapayadi Sankhya & 72 Melakarta Raga Engine (v3)
Accurate phonetic parsing (ITRANS / Harvard-Kyoto / Devanagari / Kannada / Tamil / Telugu / Malayalam),
Melakarta calculation, Swara mapping, stereo DSP WAV synthesis, and Story Card rendering.
"""
import hashlib
import hmac
import io
import os
import re
import numpy as np
from scipy.io.wavfile import write
from PIL import Image, ImageDraw, ImageFont

SECRET_KEY = os.getenv("RAGA_LICENSE_SECRET", "dev-secret-change-in-prod").encode("utf-8")
DEMO_PRO_KEY = "RAGA-DEMO-2026-PROX"

ROMAN_MAP = [
    ("kh", 2), ("gh", 4), ("ch", 6), ("jh", 8),
    ("ṭh", 2), ("ḍh", 4), ("th", 7), ("dh", 9),
    ("ph", 2), ("bh", 4), ("sh", 6), ("ṣ", 6), ("ś", 5),
    ("k", 1), ("g", 3), ("ṅ", 5),
    ("c", 6), ("j", 8), ("ñ", 0),
    ("ṭ", 1), ("ḍ", 3), ("ṇ", 5),
    ("t", 6), ("d", 8), ("n", 0),
    ("p", 1), ("b", 3), ("m", 5),
    ("y", 1), ("r", 2), ("l", 3), ("v", 4), ("w", 4),
    ("s", 7), ("h", 8), ("ḷ", 9),
]

INDIC_CONSONANT_MAPS = {
    # Devanagari
    'क': 1, 'ख': 2, 'ग': 3, 'घ': 4, 'ङ': 5, 'च': 6, 'छ': 7, 'ज': 8, 'झ': 9, 'ञ': 0,
    'ट': 1, 'ठ': 2, 'ड': 3, 'ढ': 4, 'ण': 5, 'त': 6, 'थ': 7, 'द': 8, 'ध': 9, 'न': 0,
    'प': 1, 'फ': 2, 'ब': 3, 'भ': 4, 'म': 5, 'य': 1, 'र': 2, 'ल': 3, 'व': 4, 'श': 5,
    'ष': 6, 'स': 7, 'ह': 8, 'ळ': 9,
    # Kannada
    'ಕ': 1, 'ಖ': 2, 'ಗ': 3, 'ಘ': 4, 'ಙ': 5, 'ಚ': 6, 'ಛ': 7, 'ಜ': 8, 'ಝ': 9, 'ಞ': 0,
    'ಟ': 1, 'ಠ': 2, 'ಡ': 3, 'ಢ': 4, 'ಣ': 5, 'ತ': 6, 'ಥ': 7, 'ದ': 8, 'ಧ': 9, 'ನ': 0,
    'ಪ': 1, 'ಫ': 2, 'ಬ': 3, 'ಭ': 4, 'ಮ': 5, 'ಯ': 1, 'ರ': 2, 'ಲ': 3, 'ವ': 4, 'ಶ': 5,
    'ಷ': 6, 'ಸ': 7, 'ಹ': 8, 'ಳ': 9,
    # Tamil
    'க': 1, 'ங': 5, 'ச': 6, 'ஜ': 8, 'ஞ': 0, 'ட': 1, 'ண': 5, 'த': 6, 'ந': 0, 'ன': 0,
    'ப': 1, 'ம': 5, 'ய': 1, 'ர': 2, 'ற': 2, 'ல': 3, 'ள': 9, 'ழ': 9, 'வ': 4, 'ஶ': 5,
    'ஷ': 6, 'ஸ': 7, 'ஹ': 8,
    # Telugu
    'క': 1, 'ఖ': 2, 'గ': 3, 'ఘ': 4, 'ఙ': 5, 'చ': 6, 'ఛ': 7, 'జ': 8, 'ఝ': 9, 'ఞ': 0,
    'ట': 1, 'ఠ': 2, 'డ': 3, 'ఢ': 4, 'ణ': 5, 'త': 6, 'థ': 7, 'ద': 8, 'ధ': 9, 'న': 0,
    'ప': 1, 'ఫ': 2, 'బ': 3, 'భ': 4, 'మ': 5, 'య': 1, 'ర': 2, 'ల': 3, 'వ': 4, 'శ': 5,
    'ష': 6, 'స': 7, 'హ': 8, 'ళ': 9,
    # Malayalam
    'ക': 1, 'ഖ': 2, 'ഗ': 3, 'ഘ': 4, 'ങ': 5, 'ച': 6, 'ഛ': 7, 'ജ': 8, 'ഝ': 9, 'ഞ': 0,
    'ട': 1, 'ഠ': 2, 'ഡ': 3, 'ഢ': 4, 'ണ': 5, 'ത': 6, 'ഥ': 7, 'ദ': 8, 'ധ': 9, 'ന': 0,
    'പ': 1, 'ഫ': 2, 'ബ': 3, 'ഭ': 4, 'മ': 5, 'യ': 1, 'ര': 2, 'റ': 2, 'ല': 3, 'ള': 9,
    'ഴ': 9, 'വ': 4, 'ശ': 5, 'ഷ': 6, 'സ': 7, 'ഹ': 8,
}

VIRAMAS = {'्', '್', '்', '్', '്'}


def decode_katapayadi(user_input: str):
    cleaned = user_input.strip()
    if not cleaned:
        return 29, [("Default", 29)], 29

    digits_only = re.sub(r"\D", "", cleaned)
    if digits_only and len(digits_only) == len(re.sub(r"[\s\-/.]", "", cleaned)):
        raw_num = int(digits_only)
        raga_idx = ((raw_num - 1) % 72) + 1
        breakdown = [(d, int(d)) for d in digits_only]
        return raga_idx, breakdown, raw_num

    has_indic = any(ch in INDIC_CONSONANT_MAPS for ch in cleaned)
    breakdown = []

    if has_indic:
        chars = list(cleaned)
        i = 0
        while i < len(chars):
            ch = chars[i]
            if ch in INDIC_CONSONANT_MAPS:
                if i + 1 < len(chars) and chars[i + 1] in VIRAMAS:
                    i += 2
                    continue
                breakdown.append((ch, INDIC_CONSONANT_MAPS[ch]))
            i += 1
    else:
        text = cleaned.lower()
        i = 0
        while i < len(text):
            matched = False
            for token, val in ROMAN_MAP:
                if text.startswith(token, i):
                    breakdown.append((token, val))
                    i += len(token)
                    matched = True
                    break
            if not matched:
                i += 1

    if not breakdown:
        return 29, [("Default", 29)], 29

    reversed_digits = "".join(str(val) for _, val in reversed(breakdown))
    raw_num = int(reversed_digits)
    raga_idx = ((raw_num - 1) % 72) + 1
    return raga_idx, breakdown, raw_num


MELAKARTA_NAMES = [
    "Kanakangi", "Ratnangi", "Ganamurti", "Vanaspati", "Manavati", "Tanarupi",
    "Senavati", "Hanumatodi", "Dhenuka", "Natakapriya", "Kokilapriya", "Rupavati",
    "Gayakapriya", "Vakulabharanam", "Mayamalavagowla", "Chakravakam", "Suryakantam", "Hatakambari",
    "Jhankaradhwani", "Natabhairavi", "Keeravani", "Kharaharapriya", "Gourimanohari", "Varunapriya",
    "Mararanjani", "Charukesi", "Sarasangi", "Harikambhoji", "Dheerasankarabharanam", "Naganandini",
    "Yagapriya", "Ragavardhini", "Gangeyabhushani", "Vagadheeswari", "Shulini", "Chalanata",
    "Salagam", "Jalarnavam", "Jhalavarali", "Navaneetam", "Pavani", "Raghupriya",
    "Gavambhodi", "Bhavapriya", "Shubhapantuvarali", "Shadvidamargini", "Suvarnangi", "Divyamani",
    "Dhavalambari", "Namanarayani", "Kamavardhini", "Ramapriya", "Gamanashrama", "Vishwambari",
    "Shamalangi", "Shanmukhapriya", "Simhendramadhyamam", "Hemavati", "Dharmavati", "Neetimati",
    "Kantamani", "Rishabhapriya", "Latangi", "Vachaspati", "Mechakalyani", "Chitrambari",
    "Sucharitra", "Jyotiswarupini", "Dhatuvardani", "Nasikabhushani", "Kosalam", "Rasikapriya"
]

CHAKRA_NAMES = [
    "Indu", "Netra", "Agni", "Veda", "Bana", "Rutu",
    "Rishi", "Vasu", "Brahma", "Disi", "Rudra", "Aditya"
]

SWARA_RATIOS = {
    "S": 1.0,
    "R1": 16 / 15, "R2": 9 / 8,  "R3": 6 / 5,
    "G1": 9 / 8,   "G2": 6 / 5,  "G3": 5 / 4,
    "M1": 4 / 3,   "M2": 45 / 32,
    "P": 3 / 2,
    "D1": 8 / 5,   "D2": 5 / 3,  "D3": 9 / 5,
    "N1": 5 / 3,   "N2": 9 / 5,  "N3": 15 / 8,
    "S'": 2.0
}

RG_PAIRS = [("R1", "G1"), ("R1", "G2"), ("R1", "G3"), ("R2", "G2"), ("R2", "G3"), ("R3", "G3")]
DN_PAIRS = [("D1", "N1"), ("D1", "N2"), ("D1", "N3"), ("D2", "N2"), ("D2", "N3"), ("D3", "N3")]


def get_raga_details(index_1_to_72: int):
    idx0 = index_1_to_72 - 1
    m_swara = "M1" if idx0 < 36 else "M2"
    chakra_idx = idx0 // 6
    dn_idx = idx0 % 6
    rg_idx = chakra_idx % 6

    r_swara, g_swara = RG_PAIRS[rg_idx]
    d_swara, n_swara = DN_PAIRS[dn_idx]

    scale = ["S", r_swara, g_swara, m_swara, "P", d_swara, n_swara, "S'"]
    return {
        "number": index_1_to_72,
        "name": MELAKARTA_NAMES[idx0],
        "chakra": f"{CHAKRA_NAMES[chakra_idx]} (Chakra {chakra_idx + 1})",
        "scale": scale,
    }


BINAURAL_MODES = {
    "none": 0.0,
    "gamma_focus": 40.0,
    "theta_meditation": 6.0,
}

MOOD_TEMPOS = {
    "alapana": {"dur_range": (2.8, 4.6), "gap_range": (0.4, 1.5), "glide": 0.40},
    "balanced": {"dur_range": (2.0, 3.6), "gap_range": (0.25, 1.1), "glide": 0.28},
    "tillana": {"dur_range": (0.7, 1.4), "gap_range": (0.08, 0.3), "glide": 0.12},
}


def synthesize_soundscape(
    scale: list,
    base_hz: float = 146.83,
    duration_sec: int = 30,
    binaural_mode: str = "none",
    mood: str = "alapana",
    seed: int = 42,
) -> io.BytesIO:
    sr = 44100
    total_samples = sr * duration_sec
    t = np.linspace(0, duration_sec, total_samples, endpoint=False)
    rng = np.random.default_rng(seed)

    tempo_cfg = MOOD_TEMPOS.get(mood, MOOD_TEMPOS["alapana"])

    drone_freqs = [base_hz * 0.75, base_hz * 2.0, base_hz * 2.0018, base_hz * 1.0]
    drone = np.zeros_like(t)
    for i, f in enumerate(drone_freqs):
        lfo = 0.75 + 0.25 * np.sin(2 * np.pi * (0.18 + i * 0.05) * t + i)
        wave = (
            0.55 * np.sin(2 * np.pi * f * t)
            + 0.25 * np.sin(2 * np.pi * 2 * f * t)
            + 0.12 * np.sin(2 * np.pi * 3 * f * t)
        )
        drone += wave * lfo

    drone_max = np.max(np.abs(drone))
    if drone_max > 0:
        drone = (drone / drone_max) * 0.20

    melody_L = np.zeros_like(t)
    melody_R = np.zeros_like(t)

    extended_ratios = [
        SWARA_RATIOS[scale[5]] * 0.5,
        SWARA_RATIOS[scale[6]] * 0.5,
    ] + [SWARA_RATIOS[s] for s in scale]

    cursor = 1.0
    prev_freq = base_hz * 1.0

    while cursor < duration_sec - 1.5:
        note_dur = float(rng.uniform(*tempo_cfg["dur_range"]))
        gap = float(rng.uniform(*tempo_cfg["gap_range"]))
        ratio = float(rng.choice(extended_ratios))
        target_freq = base_hz * ratio

        start_idx = int(cursor * sr)
        n_samples = min(int(note_dur * sr), total_samples - start_idx)
        if n_samples < int(0.25 * sr):
            break

        nt = np.linspace(0, n_samples / sr, n_samples, endpoint=False)
        glide_samples = min(int(tempo_cfg["glide"] * sr), n_samples)
        freq_env = np.full(n_samples, target_freq)
        if glide_samples > 0:
            freq_env[:glide_samples] = np.linspace(prev_freq, target_freq, glide_samples)

        vibrato = 1.0 + 0.0035 * np.sin(2 * np.pi * 4.5 * nt) * np.clip(nt / 1.0, 0, 1)
        phase = 2 * np.pi * np.cumsum(freq_env * vibrato) / sr

        attack = min(int(0.35 * sr), n_samples // 3)
        release = min(int(0.8 * sr), n_samples // 2)
        env = np.ones(n_samples)
        if attack > 0:
            env[:attack] = np.linspace(0, 1, attack) ** 1.5
        if release > 0:
            env[-release:] = np.linspace(1, 0, release) ** 1.5

        note_wave = (0.82 * np.sin(phase) + 0.18 * np.sin(2 * phase)) * env * 0.36

        pan = float(rng.uniform(0.3, 0.7))
        melody_L[start_idx:start_idx + n_samples] += note_wave * (1 - pan)
        melody_R[start_idx:start_idx + n_samples] += note_wave * pan

        prev_freq = target_freq
        cursor += (n_samples / sr) + gap

    delay_samples = int(0.38 * sr)
    if delay_samples < total_samples:
        melody_L[delay_samples:] += 0.35 * melody_R[:-delay_samples]
        melody_R[delay_samples:] += 0.35 * melody_L[:-delay_samples]

    beat_hz = BINAURAL_MODES.get(binaural_mode, 0.0)
    binaural_L = np.zeros_like(t)
    binaural_R = np.zeros_like(t)
    if beat_hz > 0.0:
        fade = np.ones_like(t)
        fade_len = min(int(2.0 * sr), total_samples // 3)
        if fade_len > 0:
            fade[:fade_len] = np.linspace(0, 1, fade_len)
            fade[-fade_len:] = np.linspace(1, 0, fade_len)
        binaural_L = 0.06 * np.sin(2 * np.pi * base_hz * t) * fade
        binaural_R = 0.06 * np.sin(2 * np.pi * (base_hz + beat_hz) * t) * fade

    stereo = np.vstack([drone + melody_L + binaural_L, drone + melody_R + binaural_R]).T

    peak = np.max(np.abs(stereo))
    if peak > 0:
        stereo = (stereo / peak) * 0.88

    pcm16 = np.int16(stereo * 32767)
    wav_io = io.BytesIO()
    write(wav_io, sr, pcm16)
    wav_io.seek(0)
    return wav_io


def _load_font(size: int):
    for path in [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
        "arial.ttf",
    ]:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default()


def generate_story_card(
    user_text: str,
    raga: dict,
    breakdown: list,
    raw_val: int,
    is_pro: bool = False,
) -> io.BytesIO:
    W, H = 1080, 1920
    img = Image.new("RGB", (W, H), color=(15, 18, 30))
    draw = ImageDraw.Draw(img)

    for y in range(H):
        ratio = y / H
        draw.line(
            [(0, y), (W, y)],
            fill=(int(14 + 18 * ratio), int(17 + 14 * ratio), int(32 + 28 * ratio)),
        )

    gold, soft_gold, cream, muted = (232, 185, 96), (120, 98, 60), (245, 242, 235), (165, 175, 195)
    draw.rectangle([48, 48, W - 48, H - 48], outline=soft_gold, width=3)
    draw.rectangle([64, 64, W - 64, H - 64], outline=gold, width=2)

    cx, cy = W // 2, 540
    for radius in (180, 230, 280):
        draw.ellipse([cx - radius, cy - radius, cx + radius, cy + radius], outline=soft_gold, width=2)

    font_tag = _load_font(34)
    font_title = _load_font(68)
    font_raga = _load_font(62)
    font_sub = _load_font(40)
    font_scale = _load_font(46)
    font_small = _load_font(32)

    def draw_centered(y_pos, text, font, fill):
        bbox = draw.textbbox((0, 0), text, font=font)
        text_width = bbox[2] - bbox[0]
        draw.text(((W - text_width) // 2, y_pos), text, font=font, fill=fill)

    draw_centered(150, "KATAPAYADI BIRTH RAGA", font_tag, gold)
    draw_centered(500, f"#{raga['number']}", font_title, gold)
    draw_centered(840, user_text.strip()[:28].upper(), font_title, cream)
    draw_centered(935, "RESONATES WITH MELAKARTA", font_small, muted)
    draw_centered(1020, raga["name"], font_raga, gold)
    draw_centered(1110, raga["chakra"], font_sub, muted)

    draw.rounded_rectangle([120, 1210, W - 120, 1340], radius=24, fill=(28, 33, 52), outline=soft_gold, width=2)
    draw_centered(1250, "   ".join(raga["scale"]), font_scale, cream)

    chips = "  •  ".join([f"{c}:{v}" for c, v in breakdown[:8]])
    draw_centered(1420, f"Katapayadi: {chips}", font_small, muted)
    draw_centered(1475, f"Reversed Value: {raw_val}  →  Index #{raga['number']}", font_small, gold)

    draw.line([(240, 1660), (W - 240, 1660)], fill=soft_gold, width=2)
    draw_centered(1710, "Discover your personal Carnatic Raga soundscape", font_small, cream)

    if not is_pro:
        draw_centered(1785, "katapayadi-raga.vbow2nath.workers.dev", _load_font(26), soft_gold)

    png_io = io.BytesIO()
    img.save(png_io, format="PNG")
    png_io.seek(0)
    return png_io


def generate_license_key(identifier: str) -> str:
    payload = hashlib.sha256(identifier.strip().lower().encode("utf-8")).hexdigest()[:8].upper()
    sig = hmac.new(SECRET_KEY, payload.encode("utf-8"), hashlib.sha256).hexdigest()[:4].upper()
    return f"RAGA-{payload[:4]}-{payload[4:]}-{sig}"


def verify_license_key(key: str) -> bool:
    if not key:
        return False
    cleaned = key.strip().upper()
    if cleaned == DEMO_PRO_KEY:
        return True
    parts = cleaned.split("-")
    if len(parts) != 4 or parts[0] != "RAGA":
        return False
    payload = f"{parts[1]}{parts[2]}"
    expected_sig = hmac.new(SECRET_KEY, payload.encode("utf-8"), hashlib.sha256).hexdigest()[:4].upper()
    return hmac.compare_digest(parts[3], expected_sig)
