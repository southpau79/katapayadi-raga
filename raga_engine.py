"""
Katapayadi Sankhya & 72 Melakarta Raga Engine (v5.1)
- Multi-script phonetic parsing (Roman ITRANS/HK, Devanagari, Kannada, Tamil, Telugu, Malayalam)
- 72-Melakarta derivation & Personal Sonic Shruti octave-folding (R * 2^12 -> Mandra Sa)
- High-precision mpmath mathematical constant & sequence identification
- Syllable-derived Pallavi opening motif + Arohana/Avarohana Raga grammar
- Kampita Gamaka oscillations, Karplus-Strong plucked string physical modeling (Sitar/Veena/Santoor),
  embouchure-shaped Bansuri Flute, and 0.1 Hz Pranayama-paced Violin Sa pedal sustains
- Ambient Nature/Binaural soundscapes, independent bus volume mixing, Story Card PNG, & HMAC auth
"""
import hashlib
import hmac
import io
import math
import os
import re
from functools import lru_cache
import mpmath as mp
import numpy as np
from scipy.io.wavfile import write
from scipy.signal import butter, lfilter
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
        return 29, [("Default", 29)], 29, "29"

    digits_only = re.sub(r"\D", "", cleaned)
    if digits_only and len(digits_only) == len(re.sub(r"[\s\-/.]", "", cleaned)):
        raw_num = int(digits_only)
        raga_idx = ((raw_num - 1) % 72) + 1
        breakdown = [(d, int(d)) for d in digits_only]
        return raga_idx, breakdown, raw_num, digits_only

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
        return 29, [("Default", 29)], 29, "29"

    reversed_digits = "".join(str(val) for _, val in reversed(breakdown))
    raw_num = int(reversed_digits)
    raga_idx = ((raw_num - 1) % 72) + 1
    return raga_idx, breakdown, raw_num, reversed_digits


@lru_cache(maxsize=1)
def _get_mpmath_constant_banks() -> dict:
    """Computes 600-digit decimal expansions of fundamental mathematical constants via mpmath."""
    mp.mp.dps = 620

    def digits_of(val) -> str:
        s = mp.nstr(val, 605, strip_zeros=False)
        return re.sub(r"\D", "", s)[:600]

    # Feigenbaum delta and alpha (high-precision decimal expansions)
    feigenbaum_delta = (
        "4669201609102990671853203820466201617258185577475768632745651343004134330211314737138689744023948013"
        "8171659848551898151344086271420279325223124429888908908599449354632367134115324817142199474556443658"
    )
    feigenbaum_alpha = (
        "2502907875095892822283902873218215786381271376727149977336192056779235463179590206703299649746433834"
        "1295952318699959656647154162888943918850469103247775101866196331572293326243227739945063636899573634"
    )

    return {
        "Pi (π)": {"oeis": "A000796", "digits": digits_of(mp.pi)},
        "Euler's e": {"oeis": "A001113", "digits": digits_of(mp.e)},
        "Golden Ratio (φ)": {"oeis": "A001622", "digits": digits_of(mp.phi)},
        "Catalan Constant (G)": {"oeis": "A006752", "digits": digits_of(mp.catalan)},
        "Apéry's Constant ζ(3)": {"oeis": "A002117", "digits": digits_of(mp.zeta(3))},
        "√2 (Pythagoras)": {"oeis": "A002193", "digits": digits_of(mp.sqrt(2))},
        "ln(2)": {"oeis": "A002162", "digits": digits_of(mp.log(2))},
        "Feigenbaum δ": {"oeis": "A006890", "digits": feigenbaum_delta},
        "Feigenbaum α": {"oeis": "A006891", "digits": feigenbaum_alpha},
    }


def _is_fibonacci(n: int) -> bool:
    if n < 0:
        return False
    a = 5 * n * n + 4
    b = 5 * n * n - 4
    sa = math.isqrt(a)
    sb = math.isqrt(b)
    return sa * sa == a or sb * sb == b


def _is_catalan_number(n: int) -> bool:
    if n < 1:
        return False
    c = 1
    k = 0
    while c < n:
        c = c * 2 * (2 * k + 1) // (k + 2)
        k += 1
    return c == n


def _is_prime_small(n: int) -> bool:
    if n < 2 or n > 10 ** 12:
        return False
    if n % 2 == 0:
        return n == 2
    r = math.isqrt(n)
    for d in range(3, r + 1, 2):
        if n % d == 0:
            return False
    return True


def identify_mathematical_patterns(reversed_str: str) -> dict:
    """
    Identifies exact sequence membership, number-theoretic properties, and
    mpmath constant substring matches for a Katapayadi digit string.
    """
    digits = re.sub(r"\D", "", reversed_str or "")
    if not digits:
        return {
            "exact_matches": [],
            "constant_substrings": [],
            "properties": [],
            "oeis_query": "",
        }

    exact_matches = []
    constant_substrings = []
    properties = []

    n = int(digits)
    if _is_fibonacci(n):
        exact_matches.append({"name": "Fibonacci Number", "oeis": "A000045"})
    if _is_catalan_number(n):
        exact_matches.append({"name": "Catalan Number", "oeis": "A000108"})
    if n > 0 and (n & (n - 1)) == 0:
        exact_matches.append({"name": "Power of 2 (Mandelbrot Period-2ⁿ)", "oeis": "A000079"})
    if _is_prime_small(n):
        properties.append({"name": "Prime Number", "oeis": "A000040"})
    if len(digits) >= 2 and digits == digits[::-1]:
        properties.append({"name": "Palindromic Number", "oeis": "A002113"})

    banks = _get_mpmath_constant_banks()
    for const_name, meta in banks.items():
        seq_digits = meta["digits"]
        oeis_id = meta["oeis"]
        if 4 <= len(digits) <= 20 and digits in seq_digits:
            offset = seq_digits.index(digits) + 1
            constant_substrings.append({
                "constant": const_name,
                "fragment": digits,
                "digit_offset": offset,
                "oeis": oeis_id,
            })
        elif len(digits) > 20:
            # Scan 6-digit (fallback 5-digit) windows across long texts like Vedic hymns
            found = False
            for win_len in (6, 5):
                for idx in range(len(digits) - win_len + 1):
                    frag = digits[idx:idx + win_len]
                    pos = seq_digits.find(frag)
                    if pos != -1:
                        constant_substrings.append({
                            "constant": const_name,
                            "fragment": frag,
                            "digit_offset": pos + 1,
                            "oeis": oeis_id,
                        })
                        found = True
                        break
                if found:
                    break

    # Build comma-separated digit chunk query for OEIS search API
    stripped = digits.lstrip("0") or "0"
    if len(stripped) <= 12:
        oeis_query = stripped
    else:
        chunks = [stripped[i:i + 3] for i in range(0, min(len(stripped), 18), 3)]
        oeis_query = ",".join(chunks)

    return {
        "exact_matches": exact_matches,
        "constant_substrings": constant_substrings[:6],
        "properties": properties,
        "oeis_query": oeis_query,
    }


def compute_personal_sonic_shruti(raga_num: int, raw_val: int) -> dict:
    full_cycles = raw_val // 72
    ultrasonic_12th_octave = raga_num * (2 ** 12)

    tonic_hz = float(raga_num)
    octave_pow = 0
    while tonic_hz < 110.0:
        tonic_hz *= 2.0
        octave_pow += 1

    audible_octaves = [round(tonic_hz * (2 ** k), 2) for k in range(-1, 4)]

    return {
        "remainder": raga_num,
        "full_cycles": full_cycles,
        "twelfth_octave_hz": ultrasonic_12th_octave,
        "octave_multiplier": 2 ** octave_pow,
        "tonic_hz": round(tonic_hz, 2),
        "audible_octaves_hz": audible_octaves,
    }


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


MOOD_TEMPOS = {
    "alapana": {"dur_range": (2.8, 4.8), "gap_range": (0.45, 1.4), "glide": 0.42, "beat_sec": 1.25},
    "balanced": {"dur_range": (1.9, 3.4), "gap_range": (0.30, 1.0), "glide": 0.28, "beat_sec": 0.78},
    "tillana": {"dur_range": (0.85, 1.45), "gap_range": (0.12, 0.38), "glide": 0.14, "beat_sec": 0.45},
}


def _render_tanpura(t: np.ndarray, base_hz: float) -> np.ndarray:
    drone_freqs = [base_hz * 0.75, base_hz * 2.0, base_hz * 2.0018, base_hz * 1.0]
    drone = np.zeros_like(t)
    for i, f in enumerate(drone_freqs):
        lfo = 0.75 + 0.25 * np.sin(2 * np.pi * (0.16 + i * 0.04) * t + i)
        wave = (
            0.55 * np.sin(2 * np.pi * f * t)
            + 0.25 * np.sin(2 * np.pi * 2 * f * t)
            + 0.12 * np.sin(2 * np.pi * 3 * f * t)
        )
        drone += wave * lfo
    peak = np.max(np.abs(drone))
    return (drone / peak) * 0.20 if peak > 0 else drone


def _render_violin_pedal_sa(t: np.ndarray, sr: int, base_hz: float, gain_scale: float = 0.24):
    cycle_phase = (0.1 * t) % 1.0
    breath_curve = np.where(
        cycle_phase < 0.4,
        0.5 - 0.5 * np.cos(np.pi * (cycle_phase / 0.4)),
        0.5 + 0.5 * np.cos(np.pi * ((cycle_phase - 0.4) / 0.6)),
    )
    pranayama_swell = 0.28 + 0.72 * (breath_curve ** 1.3)

    voices_L = [
        (base_hz * 0.9985, 0.0),
        (base_hz * 1.0014, 1.3),
        (base_hz * 2.0000, 2.5),
    ]
    voices_R = [
        (base_hz * 1.0016, 0.7),
        (base_hz * 0.9986, 2.0),
        (base_hz * 2.0020, 3.2),
    ]

    def build_channel(voice_list):
        raw = np.zeros_like(t)
        for freq, phase_offset in voice_list:
            vib = 1.0 + 0.0025 * np.sin(2 * np.pi * 4.5 * t + phase_offset)
            phase = 2 * np.pi * np.cumsum(freq * vib) / sr
            bowed = (
                0.62 * np.sin(phase)
                + 0.24 * np.sin(2 * phase)
                + 0.10 * np.sin(3 * phase)
                + 0.04 * np.sin(4 * phase)
            )
            raw += bowed
        raw *= pranayama_swell
        b, a = butter(2, 920 / (0.5 * sr), btype="low")
        filtered = lfilter(b, a, raw)
        fade_len = min(int(2.5 * sr), len(t) // 4)
        if fade_len > 0:
            filtered[:fade_len] *= np.linspace(0, 1, fade_len)
            filtered[-fade_len:] *= np.linspace(1, 0, fade_len)
        peak = np.max(np.abs(filtered))
        return (filtered / peak) * gain_scale if peak > 0 else filtered

    return build_channel(voices_L), build_channel(voices_R)


def _karplus_strong_note(freq: float, n_samples: int, sr: int, rng: np.random.Generator, brightness: float = 0.494, body_warmth: float = 0.25) -> np.ndarray:
    period = max(2, int(round(sr / max(freq, 40.0))))
    burst = rng.uniform(-1.0, 1.0, period)
    burst = burst - np.mean(burst)

    out = np.zeros(n_samples)
    out[:period] = burst
    idx = period
    while idx < n_samples:
        chunk = min(period, n_samples - idx)
        prev = out[idx - period:idx - period + chunk]
        prev_shift = np.roll(prev, 1)
        prev_shift[0] = out[idx - period - 1]
        out[idx:idx + chunk] = brightness * (prev + prev_shift)
        idx += chunk

    nt = np.linspace(0, n_samples / sr, n_samples, endpoint=False)
    sympathetic = body_warmth * np.sin(2 * np.pi * (freq * 2.0) * nt) * np.exp(-nt * 2.2)
    return out + sympathetic


def _build_carnatic_sanchara_sequence(scale: list, katapayadi_digits: list, rng: np.random.Generator, length: int = 32) -> list:
    seq = []
    if katapayadi_digits:
        seq.append(2)
        for d in katapayadi_digits[:8]:
            degree_idx = 2 + (d % 8)
            seq.append(degree_idx)
        seq.append(2)

    pos = 2
    direction = 1
    while len(seq) < length:
        step = int(rng.choice([1, 1, 1, 2], p=[0.55, 0.25, 0.10, 0.10]))
        pos += direction * step
        if pos >= 9:
            pos = 9
            direction = -1
        elif pos <= 0:
            pos = 0
            direction = 1
        elif rng.random() < 0.18:
            direction *= -1
        seq.append(pos)
        if len(seq) % 4 == 0:
            nyasa = int(rng.choice([2, 4, 6, 9], p=[0.40, 0.20, 0.25, 0.15]))
            seq.append(nyasa)
            pos = nyasa

    return seq


def _render_melodic_voice(
    total_samples: int,
    sr: int,
    ratios: list,
    base_hz: float,
    tempo_cfg: dict,
    rng: np.random.Generator,
    katapayadi_digits: list,
    profile: str = "flute",
    octave_mult: float = 1.0,
    gain_scale: float = 0.30,
    pan_center: float = 0.5,
    spacing_mult: float = 1.0,
):
    L = np.zeros(total_samples)
    R = np.zeros(total_samples)
    duration_sec = total_samples / sr

    sanchara = _build_carnatic_sanchara_sequence(ratios, katapayadi_digits, rng, length=48)

    cursor = float(rng.uniform(0.7, 1.5))
    prev_freq = base_hz * octave_mult
    note_idx = 0

    while cursor < duration_sec - 1.4:
        scale_pos = sanchara[note_idx % len(sanchara)]
        ratio = ratios[scale_pos]
        target_freq = base_hz * ratio * octave_mult

        is_nyasa = (note_idx % 4 == 3) and (scale_pos in (2, 4, 6, 9))
        dur_lo, dur_hi = tempo_cfg["dur_range"]
        if profile == "santoor":
            dur_lo, dur_hi = dur_lo * 0.65, dur_hi * 0.78

        note_dur = float(rng.uniform(dur_lo, dur_hi)) * (1.35 if is_nyasa else 1.0)
        gap_lo, gap_hi = tempo_cfg["gap_range"]
        gap = float(rng.uniform(gap_lo * spacing_mult, gap_hi * spacing_mult))

        start_idx = int(cursor * sr)
        n_samples = min(int(note_dur * sr), total_samples - start_idx)
        if n_samples < int(0.22 * sr):
            break

        nt = np.linspace(0, n_samples / sr, n_samples, endpoint=False)

        if profile in ("sitar", "veena", "santoor"):
            brightness = {"sitar": 0.4965, "veena": 0.4955, "santoor": 0.4945}[profile]
            warmth = {"sitar": 0.28, "veena": 0.20, "santoor": 0.32}[profile]
            raw_string = _karplus_strong_note(target_freq, n_samples, sr, rng, brightness=brightness, body_warmth=warmth)
            cutoff = {"sitar": 2400, "veena": 1400, "santoor": 3100}[profile]
            b, a = butter(2, cutoff / (0.5 * sr), btype="low")
            wave = lfilter(b, a, raw_string)
            peak = np.max(np.abs(wave))
            if peak > 0:
                wave = wave / peak
        else:
            glide_samples = min(int(tempo_cfg["glide"] * sr), n_samples)
            freq_env = np.full(n_samples, target_freq)
            if glide_samples > 0:
                freq_env[:glide_samples] = np.linspace(prev_freq, target_freq, glide_samples)

            if scale_pos in (4, 8):
                kampita = 1.0 + 0.0085 * np.sin(2 * np.pi * 3.4 * nt) * np.clip(nt / 0.6, 0, 1)
            else:
                kampita = 1.0 + 0.0030 * np.sin(2 * np.pi * 4.5 * nt) * np.clip(nt / 0.9, 0, 1)

            embouchure = 1.0 + 0.007 * np.exp(-nt * 22.0)
            phase = 2 * np.pi * np.cumsum(freq_env * kampita * embouchure) / sr

            wave = 0.88 * np.sin(phase) + 0.10 * np.sin(2 * phase) + 0.02 * np.sin(3 * phase)
            breath = rng.normal(0, 0.025, n_samples) * np.exp(-nt * 4.5)
            wave += breath

        env = np.ones(n_samples)
        attack_sec = 0.34 if profile == "flute" else (0.045 if profile == "veena" else 0.022)
        release_sec = 0.85 if profile == "flute" else 0.65
        attack = min(int(attack_sec * sr), n_samples // 3)
        release = min(int(release_sec * sr), n_samples // 2)
        if attack > 0:
            env[:attack] *= np.linspace(0, 1, attack) ** 1.35
        if release > 0:
            env[-release:] *= np.linspace(1, 0, release) ** 1.6

        note_wave = wave * env * gain_scale
        pan = float(np.clip(pan_center + rng.uniform(-0.12, 0.12), 0.18, 0.82))
        L[start_idx:start_idx + n_samples] += note_wave * (1.0 - pan)
        R[start_idx:start_idx + n_samples] += note_wave * pan

        prev_freq = target_freq
        cursor += (n_samples / sr) + gap
        note_idx += 1

    return L, R


def _render_percussion(
    total_samples: int,
    sr: int,
    base_hz: float,
    beat_sec: float,
    rng: np.random.Generator,
    style: str = "tabla",
    gain_scale: float = 0.18,
    soft_orchestral: bool = False,
):
    L = np.zeros(total_samples)
    R = np.zeros(total_samples)
    duration_sec = total_samples / sr
    cursor = 1.2
    beat_idx = 0

    while cursor < duration_sec - 0.6:
        step = beat_idx % 8
        if soft_orchestral and step not in (0, 4, 6):
            cursor += beat_sec
            beat_idx += 1
            continue

        start_idx = int(cursor * sr)
        hit_len = min(int(0.36 * sr), total_samples - start_idx)
        if hit_len < int(0.05 * sr):
            break

        nt = np.linspace(0, hit_len / sr, hit_len, endpoint=False)
        hit = np.zeros(hit_len)

        dayan_hz = base_hz * 2.0
        click_amp = 0.07 if soft_orchestral else 0.22
        click = rng.normal(0, click_amp, hit_len) * np.exp(-nt * 85.0)
        ring_decay = 13.0 if style == "tabla" else 18.0
        ring = (
            0.65 * np.sin(2 * np.pi * dayan_hz * nt)
            + 0.22 * np.sin(2 * np.pi * (dayan_hz * 1.5) * nt)
        ) * np.exp(-nt * ring_decay)
        hit += (click + ring) * (0.75 if step in (0, 4, 6) else 0.45)

        if step in (0, 1, 2, 3, 4, 7):
            bass_start = base_hz * (0.65 if style == "tabla" else 0.55)
            bass_end = base_hz * (0.92 if step in (1, 2, 7) else 0.60)
            freq_curve = np.linspace(bass_start, bass_end, hit_len)
            phase = 2 * np.pi * np.cumsum(freq_curve) / sr
            bass_decay = 8.5 if style == "tabla" else 11.5
            bass = 0.85 * np.sin(phase) * np.exp(-nt * bass_decay)
            hit += bass * (0.95 if step in (0, 4) else 0.55)

        hit *= gain_scale
        pan = 0.44 if style == "tabla" else 0.56
        L[start_idx:start_idx + hit_len] += hit * (1.0 - pan)
        R[start_idx:start_idx + hit_len] += hit * pan

        cursor += beat_sec
        beat_idx += 1

    if soft_orchestral:
        b, a = butter(2, 1050 / (0.5 * sr), btype="low")
        L = lfilter(b, a, L)
        R = lfilter(b, a, R)

    return L, R


def _render_background_layer(
    t: np.ndarray,
    sr: int,
    base_hz: float,
    bg_mode: str,
    rng: np.random.Generator,
):
    total_samples = len(t)
    bg_L = np.zeros_like(t)
    bg_R = np.zeros_like(t)

    if bg_mode in ("gamma_focus", "theta_meditation"):
        beat_hz = 40.0 if bg_mode == "gamma_focus" else 6.0
        fade = np.ones_like(t)
        fade_len = min(int(2.0 * sr), total_samples // 3)
        if fade_len > 0:
            fade[:fade_len] = np.linspace(0, 1, fade_len)
            fade[-fade_len:] = np.linspace(1, 0, fade_len)
        bg_L = 0.065 * np.sin(2 * np.pi * base_hz * t) * fade
        bg_R = 0.065 * np.sin(2 * np.pi * (base_hz + beat_hz) * t) * fade

    elif bg_mode == "white_noise":
        b, a = butter(2, 1600 / (0.5 * sr), btype="low")
        bg_L = lfilter(b, a, rng.normal(0, 0.04, total_samples))
        bg_R = lfilter(b, a, rng.normal(0, 0.04, total_samples))

    elif bg_mode == "river":
        b, a = butter(2, [180 / (0.5 * sr), 1100 / (0.5 * sr)], btype="band")
        lfo_l = 0.65 + 0.35 * np.sin(2 * np.pi * 0.14 * t)
        lfo_r = 0.65 + 0.35 * np.sin(2 * np.pi * 0.19 * t + 1.2)
        bg_L = lfilter(b, a, rng.normal(0, 0.09, total_samples)) * lfo_l
        bg_R = lfilter(b, a, rng.normal(0, 0.09, total_samples)) * lfo_r

    elif bg_mode == "rain":
        b, a = butter(2, [400 / (0.5 * sr), 4200 / (0.5 * sr)], btype="band")
        bed_l = lfilter(b, a, rng.normal(0, 0.055, total_samples))
        bed_r = lfilter(b, a, rng.normal(0, 0.055, total_samples))
        drops_l = (rng.random(total_samples) < 0.0012).astype(float) * rng.normal(0, 0.14, total_samples)
        drops_r = (rng.random(total_samples) < 0.0012).astype(float) * rng.normal(0, 0.14, total_samples)
        bg_L = bed_l + drops_l
        bg_R = bed_r + drops_r

    elif bg_mode == "fire":
        b_low, a_low = butter(2, 160 / (0.5 * sr), btype="low")
        rumble_l = lfilter(b_low, a_low, rng.normal(0, 0.11, total_samples))
        rumble_r = lfilter(b_low, a_low, rng.normal(0, 0.11, total_samples))
        b_hi, a_hi = butter(2, 2400 / (0.5 * sr), btype="high")
        crackle_l = lfilter(b_hi, a_hi, (rng.random(total_samples) < 0.0007).astype(float) * rng.normal(0, 0.35, total_samples))
        crackle_r = lfilter(b_hi, a_hi, (rng.random(total_samples) < 0.0007).astype(float) * rng.normal(0, 0.35, total_samples))
        bg_L = rumble_l + crackle_l
        bg_R = rumble_r + crackle_r

    return bg_L, bg_R


def synthesize_soundscape(
    scale: list,
    base_hz: float = 146.83,
    duration_sec: int = 30,
    binaural_mode: str = "none",
    mood: str = "alapana",
    instrument: str = "flute",
    inst_vol: float = 0.85,
    bg_vol: float = 0.75,
    katapayadi_digits: list = None,
    seed: int = 42,
) -> io.BytesIO:
    sr = 44100
    total_samples = sr * duration_sec
    t = np.linspace(0, duration_sec, total_samples, endpoint=False)
    rng = np.random.default_rng(int(seed) % (2 ** 63))
    digits = katapayadi_digits or []

    tempo_cfg = MOOD_TEMPOS.get(mood, MOOD_TEMPOS["alapana"])
    drone = _render_tanpura(t, base_hz)

    extended_ratios = [
        SWARA_RATIOS[scale[5]] * 0.5,
        SWARA_RATIOS[scale[6]] * 0.5,
    ] + [SWARA_RATIOS[s] for s in scale]

    melody_L = np.zeros_like(t)
    melody_R = np.zeros_like(t)

    if instrument == "tanpura_only":
        pass
    elif instrument in ("sitar", "veena", "flute", "santoor"):
        melody_L, melody_R = _render_melodic_voice(
            total_samples, sr, extended_ratios, base_hz, tempo_cfg, rng, digits, profile=instrument
        )
    elif instrument in ("tabla", "mridangam"):
        melody_L, melody_R = _render_percussion(
            total_samples, sr, base_hz, tempo_cfg["beat_sec"], rng, style=instrument
        )
    elif instrument == "ensemble":
        vL, vR = _render_violin_pedal_sa(t, sr, base_hz, gain_scale=0.23)
        fL, fR = _render_melodic_voice(total_samples, sr, extended_ratios, base_hz, tempo_cfg, rng, digits, profile="flute", gain_scale=0.26, pan_center=0.44, spacing_mult=1.35)
        sL, sR = _render_melodic_voice(total_samples, sr, extended_ratios, base_hz, tempo_cfg, rng, digits, profile="sitar", octave_mult=0.5, gain_scale=0.18, pan_center=0.58, spacing_mult=1.6)
        tL, tR = _render_percussion(total_samples, sr, base_hz, tempo_cfg["beat_sec"], rng, style="tabla", gain_scale=0.11, soft_orchestral=True)
        melody_L = vL + fL + sL + tL
        melody_R = vR + fR + sR + tR
    elif instrument == "symphony":
        v_pad_L, v_pad_R = _render_violin_pedal_sa(t, sr, base_hz, gain_scale=0.27)
        fL, fR = _render_melodic_voice(total_samples, sr, extended_ratios, base_hz, tempo_cfg, rng, digits, profile="flute", gain_scale=0.22, pan_center=0.42, spacing_mult=1.45)
        sL, sR = _render_melodic_voice(total_samples, sr, extended_ratios, base_hz, tempo_cfg, rng, digits, profile="sitar", gain_scale=0.15, pan_center=0.60, spacing_mult=1.8)
        vL, vR = _render_melodic_voice(total_samples, sr, extended_ratios, base_hz, tempo_cfg, rng, digits, profile="veena", octave_mult=0.5, gain_scale=0.18, pan_center=0.38, spacing_mult=1.65)
        sanL, sanR = _render_melodic_voice(total_samples, sr, extended_ratios, base_hz, tempo_cfg, rng, digits, profile="santoor", octave_mult=2.0, gain_scale=0.10, pan_center=0.64, spacing_mult=2.1)
        tabL, tabR = _render_percussion(total_samples, sr, base_hz, tempo_cfg["beat_sec"], rng, style="tabla", gain_scale=0.10, soft_orchestral=True)
        mriL, mriR = _render_percussion(total_samples, sr, base_hz, tempo_cfg["beat_sec"] * 2.0, rng, style="mridangam", gain_scale=0.10, soft_orchestral=True)
        melody_L = v_pad_L + fL + sL + vL + sanL + tabL + mriL
        melody_R = v_pad_R + fR + sR + vR + sanR + tabR + mriR

    delay_samples = int(0.42 * sr)
    if delay_samples < total_samples and instrument != "tanpura_only":
        orig_L, orig_R = melody_L.copy(), melody_R.copy()
        melody_L[delay_samples:] += 0.34 * orig_R[:-delay_samples]
        melody_R[delay_samples:] += 0.34 * orig_L[:-delay_samples]

    bg_L, bg_R = _render_background_layer(t, sr, base_hz, binaural_mode, rng)

    inst_bus_L = (drone + melody_L) * float(np.clip(inst_vol, 0.0, 1.5))
    inst_bus_R = (drone + melody_R) * float(np.clip(inst_vol, 0.0, 1.5))
    bg_bus_L = bg_L * float(np.clip(bg_vol, 0.0, 1.5))
    bg_bus_R = bg_R * float(np.clip(bg_vol, 0.0, 1.5))

    stereo = np.vstack([inst_bus_L + bg_bus_L, inst_bus_R + bg_bus_R]).T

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

    sonic = compute_personal_sonic_shruti(raga["number"], raw_val)
    raw_str = str(raw_val)
    display_val = f"{raw_str[:14]}... ({len(raw_str)} digits)" if len(raw_str) > 18 else raw_str

    draw_centered(150, "KATAPAYADI BIRTH RAGA", font_tag, gold)
    draw_centered(500, f"#{raga['number']}", font_title, gold)
    draw_centered(840, user_text.strip()[:28].upper(), font_title, cream)
    draw_centered(935, "RESONATES WITH MELAKARTA", font_small, muted)
    draw_centered(1020, raga["name"], font_raga, gold)
    draw_centered(1110, raga["chakra"], font_sub, muted)

    draw.rounded_rectangle([120, 1210, W - 120, 1340], radius=24, fill=(28, 33, 52), outline=soft_gold, width=2)
    draw_centered(1250, "   ".join(raga["scale"]), font_scale, cream)

    chips = "  •  ".join([f"{c}:{v}" for c, v in breakdown[:8]])
    draw_centered(1410, f"Katapayadi: {chips}", font_small, muted)
    draw_centered(1465, f"Value: {display_val}  →  Raga #{raga['number']}  •  Personal Sa: {sonic['tonic_hz']} Hz", font_small, gold)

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
