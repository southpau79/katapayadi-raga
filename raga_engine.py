import hashlib
import io
import math
import re
import struct
import wave
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import numpy as np

# 72 Melakarta Ragas grouped into 12 Chakras (6 ragas per chakra)
CHAKRAS = [
    "Indu", "Netra", "Agni", "Veda", "Bana", "Rutu",
    "Rishi", "Vasu", "Brahma", "Disi", "Rudra", "Aditya"
]

MELAKARTAS = [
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

# Just-intonation Carnatic Sruti frequency ratios relative to Shadjam (S)
SEMITONE_RATIOS = [
    1.0,        # 0: S
    16.0 / 15,  # 1: R1
    9.0 / 8,    # 2: R2 / G1
    6.0 / 5,    # 3: R3 / G2
    5.0 / 4,    # 4: G3
    4.0 / 3,    # 5: M1
    45.0 / 32,  # 6: M2
    3.0 / 2,    # 7: P
    8.0 / 5,    # 8: D1
    5.0 / 3,    # 9: D2 / N1
    9.0 / 5,    # 10: D3 / N2
    15.0 / 8,   # 11: N3
    2.0         # 12: S'
]

# Indic Unicode consonant offset mapping for Katapayadi Sankhya
# Offsets relative to each script's 'ka' (velar voiceless unaspirated stop)
INDIC_SCRIPT_BASES = [
    ("Devanagari", 0x0915),
    ("Kannada",    0x0C95),
    ("Telugu",     0x0C15),
    ("Tamil",      0x0B95),
    ("Malayalam",  0x0D15),
]

# Offset from 'ka' -> Katapayadi digit (1..9, 0)
INDIC_OFFSET_MAP = {
    0: 1,   # ka
    1: 2,   # kha
    2: 3,   # ga
    3: 4,   # gha
    4: 5,   # nga
    5: 6,   # cha
    6: 7,   # chha
    7: 8,   # ja
    8: 9,   # jha
    9: 0,   # nya
    10: 1,  # ta (retroflex)
    11: 2,  # tha
    12: 3,  # da
    13: 4,  # dha
    14: 5,  # na (retroflex)
    15: 6,  # ta (dental)
    16: 7,  # tha
    17: 8,  # da
    18: 9,  # dha
    19: 0,  # na (dental)
    21: 1,  # pa
    22: 2,  # pha
    23: 3,  # ba
    24: 4,  # bha
    25: 5,  # ma
    26: 1,  # ya
    27: 2,  # ra
    28: 2,  # rra (Dravidian)
    29: 3,  # la
    30: 3,  # lla
    31: 3,  # zha
    32: 4,  # va
    33: 5,  # sha (palatal)
    34: 6,  # sha (retroflex)
    35: 7,  # sa
    36: 8,  # ha
}

ROMAN_DIGRAPHS = [
    ("kh", 2), ("gh", 4), ("ng", 5),
    ("chh", 7), ("ch", 6), ("jh", 9), ("ny", 0),
    ("th", 7), ("dh", 9), ("ph", 2), ("bh", 4),
    ("sh", 5),
]

ROMAN_SINGLES = {
    "k": 1, "g": 3, "c": 6, "j": 8,
    "t": 6, "d": 8, "n": 0,
    "p": 1, "b": 3, "m": 5,
    "y": 1, "r": 2, "l": 3, "v": 4, "w": 4,
    "s": 7, "h": 8, "z": 8, "f": 1, "q": 1,
}


@dataclass
class RagaInfo:
    number: int
    name: str
    chakra_number: int
    chakra_name: str
    swara_text: str
    semitones: List[int]
    breakdown_text: str
    raw_digits: List[int]


def extract_katapayadi_tokens(text: str) -> List[Tuple[str, int]]:
    """Extracts (consonant_token, katapayadi_digit) pairs across Indic and Roman scripts."""
    tokens: List[Tuple[str, int]] = []
    cleaned = text.strip()
    i = 0
    while i < len(cleaned):
        ch = cleaned[i]
        code = ord(ch)

        # Check Indic scripts
        matched_indic = False
        for _, base in INDIC_SCRIPT_BASES:
            offset = code - base
            if offset in INDIC_OFFSET_MAP:
                # Check if followed by Virama/Halant (dead consonant without vowel)
                next_code = ord(cleaned[i + 1]) if i + 1 < len(cleaned) else 0
                is_halant = (next_code - base) == 56  # Virama offset is +56 across Devanagari/Kannada/Telugu/Tamil/Malayalam
                if not is_halant:
                    tokens.append((ch, INDIC_OFFSET_MAP[offset]))
                matched_indic = True
                break
        if matched_indic:
            i += 1
            continue

        # Check Roman letters (case-insensitive)
        lower_sub = cleaned[i:].lower()
        if "a" <= lower_sub[0] <= "z":
            digraph_hit = False
            for dg, val in ROMAN_DIGRAPHS:
                if lower_sub.startswith(dg):
                    tokens.append((cleaned[i:i + len(dg)], val))
                    i += len(dg)
                    digraph_hit = True
                    break
            if digraph_hit:
                continue

            c = lower_sub[0]
            if c in ROMAN_SINGLES:
                tokens.append((cleaned[i], ROMAN_SINGLES[c]))
        i += 1

    return tokens


def compute_katapayadi_raga(text: str) -> RagaInfo:
    """Computes the 1-based Melakarta raga (1..72) and breakdown metadata from text or YYYY-MM-DD."""
    cleaned = (text or "").strip()
    if not cleaned:
        cleaned = "Ananya"

    # Birth date path (YYYY-MM-DD)
    if re.match(r"^\d{4}-\d{2}-\d{2}$", cleaned):
        digits = [int(d) for d in cleaned.replace("-", "")]
        total = sum(digits)
        raga_num = ((total - 1) % 72) + 1
        breakdown = f"Date Numerology: {'+'.join(map(str, digits))} = {total} → Raga #{raga_num}"
        return _build_raga_info(raga_num, breakdown, digits)

    tokens = extract_katapayadi_tokens(cleaned)
    if not tokens:
        # Pure vowel / symbol fallback
        h = sum(ord(c) for c in cleaned)
        raga_num = (h % 72) + 1
        return _build_raga_info(raga_num, f"Vowel Resonance → Raga #{raga_num}", [raga_num])

    # Traditional Katapayadi takes the first 2 (or up to 3) syllables and reverses digits (Ankanam Vamato Gatih)
    selected = tokens[:3] if len(tokens) >= 3 else tokens[:2]
    digits = [d for _, d in selected]
    reversed_digits = list(reversed(digits))
    reversed_num = int("".join(map(str, reversed_digits)))

    if reversed_num == 0:
        raga_num = 72
    else:
        raga_num = ((reversed_num - 1) % 72) + 1

    chain = " → ".join(f"{tok}:{dig}" for tok, dig in selected)
    rev_str = "".join(map(str, reversed_digits))
    breakdown = f"Kaṭapayādi: {chain} | Reversed: {rev_str}"
    return _build_raga_info(raga_num, breakdown, digits)


def _build_raga_info(raga_num: int, breakdown: str, digits: List[int]) -> RagaInfo:
    idx = raga_num - 1
    chakra_idx = idx // 6
    pos_in_chakra = idx % 6
    m = 1 if chakra_idx < 6 else 2

    rg_pairs = [(1, 1), (1, 2), (1, 3), (2, 2), (2, 3), (3, 3)]
    r, g = rg_pairs[chakra_idx % 6]
    d, n = rg_pairs[pos_in_chakra]

    r_semi = {1: 1, 2: 2, 3: 3}[r]
    g_semi = {1: 2, 2: 3, 3: 4}[g]
    m_semi = 5 if m == 1 else 6
    d_semi = {1: 8, 2: 9, 3: 10}[d]
    n_semi = {1: 9, 2: 10, 3: 11}[n]

    return RagaInfo(
        number=raga_num,
        name=MELAKARTAS[idx],
        chakra_number=chakra_idx + 1,
        chakra_name=CHAKRAS[chakra_idx],
        swara_text=f"S R{r} G{g} M{m} P D{d} N{n} S'",
        semitones=[0, r_semi, g_semi, m_semi, 7, d_semi, n_semi, 12],
        breakdown_text=breakdown,
        raw_digits=digits
    )


def _seeded_rng(text: str) -> np.random.Generator:
    """Creates a deterministic NumPy RNG seeded by SHA-256 of the input text."""
    digest = hashlib.sha256(text.encode("utf-8")).digest()
    seed_int = int.from_bytes(digest[:8], "big")
    return np.random.default_rng(seed_int)


def _build_carnatic_sanchara(name: str, raga_number: int, mood: str = "tala") -> list[tuple[int, float]]:
    """
    Generates a deterministic 28-note Carnatic melodic phrase (scale_index, duration_sec)
    shaped by the selected mood ('alapana', 'tala', or 'tillana').
    """
    digest = hashlib.sha256(f"{name.strip().lower()}:{raga_number}:{mood}".encode("utf-8")).digest()
    rng = random.Random(int.from_bytes(digest[:8], "big"))

    # Mood-specific duration tables (regular steps vs. phrase-ending hold)
    mood_timings = {
        "alapana": {"steps": [0.95, 1.35, 1.85], "hold": 2.20},
        "tala":    {"steps": [0.38, 0.55, 0.55, 1.05], "hold": 1.15},
        "tillana": {"steps": [0.20, 0.22, 0.32, 0.42], "hold": 0.48},
    }
    timing = mood_timings.get(mood, mood_timings["tala"])

    jiva_indices = [2, 3, 4, 6]  # Ga, Ma, Pa, Ni
    phrase: list[tuple[int, float]] = [(0, timing["hold"])]  # Anchor on Sa

    for step in range(1, 27):
        if step % 4 == 0:
            idx = rng.choice(jiva_indices)
            dur = timing["hold"]
        else:
            prev_idx = phrase[-1][0]
            jump = rng.choice([-2, -1, -1, 0, 1, 1, 2])
            idx = max(0, min(7, prev_idx + jump))
            dur = rng.choice(timing["steps"])
        phrase.append((idx, dur))

    phrase.append((0, timing["hold"] * 1.25))  # Resolve back to Sa
    return phrase



def synthesize_raga_wav(
    text: str,
    tonic_hz: float = 146.83,
    duration_sec: int = 15,
    binaural_mode: str = "gamma",
    mood: str = "tala",
    sample_rate: int = 44100
) -> Tuple[bytes, RagaInfo]:
    """
    Synthesizes a 16-bit stereo WAV featuring:
    1. Name-seeded Carnatic Sancharas (melodic motifs) & Tala phrasing
    2. Continuous microtonal Gamaka pitch glides + vibrato on Ga, Ma, Ni
    3. Chakra-grouped harmonic timbres (Flute, Veena, Violin/Ensemble)
    4. Rich Tanpura harmonic drone (Sa - Pa - Upper Sa)
    5. Optional stereo Binaural Entrainment (Gamma 40 Hz or Theta 6 Hz)
    """
    raga = compute_katapayadi_raga(text)
    sanchara = _build_carnatic_sanchara(text, raga["raga_number"], mood=mood)  # <-- PASS MOOD

    # Faster snap in Tillana, deeper pitch slide in Alapana
    glide_sec = {"alapana": 0.28, "tala": 0.15, "tillana": 0.06}.get(mood, 0.15)
    rng = _seeded_rng(f"{text.strip()}:{raga.number}")
    total_samples = int(duration_sec * sample_rate)
    t_global = np.linspace(0.0, duration_sec, total_samples, endpoint=False)

    # 1. Tanpura Drone Bed (Sa, Pa, Upper Sa with gentle low-pass harmonic warmth)
    drone = np.zeros(total_samples, dtype=np.float64)
    drone_ratios = [(1.0, 0.14), (1.5, 0.09), (2.0, 0.06)]
    for ratio, amp in drone_ratios:
        f0 = tonic_hz * ratio
        # Sawtooth approximation via first 5 harmonics for warm acoustic buzz
        for h in range(1, 6):
            drone += (amp / (h ** 1.35)) * np.sin(2.0 * np.pi * (f0 * h) * t_global)

    # Gentle LFO breathing on the Tanpura drone
    drone *= (0.88 + 0.12 * np.sin(2.0 * np.pi * 0.25 * t_global))

    # 2. Expressive Melody Track with Gamaka Glides & Chakra Timbre
    melody = np.zeros(total_samples, dtype=np.float64)
    sanchara = _build_carnatic_sanchara(raga, rng, length=28)

    # Chakra group determines harmonic richness (1-4: Flute, 5-8: Veena, 9-12: Bowed/Ensemble)
    chakra_group = (raga.chakra_number - 1) // 4
    if chakra_group == 0:
        harmonic_weights = [(1, 1.0), (2, 0.18), (3, 0.05)]              # Pure Bansuri/Flute
    elif chakra_group == 1:
        harmonic_weights = [(1, 1.0), (2, 0.45), (3, 0.25), (4, 0.12)]   # Plucked Veena
    else:
        harmonic_weights = [(1, 1.0), (2, 0.55), (3, 0.35), (4, 0.22), (5, 0.14)]  # Rich Violin/Ensemble

    cursor = 0
    step = 0
    while cursor < total_samples:
        scale_pos, note_dur = sanchara[step % len(sanchara)]
        note_samples = min(int(note_dur * sample_rate), total_samples - cursor)
        if note_samples <= 0:
            break

        t_note = np.linspace(0.0, note_samples / sample_rate, note_samples, endpoint=False)
        target_semi = raga.semitones[scale_pos]
        target_freq = tonic_hz * 2.0 * SEMITONE_RATIOS[target_semi]

        # Build instantaneous frequency trajectory with Gamaka glide + Kampita vibrato
        freq_curve = np.full(note_samples, target_freq, dtype=np.float64)

        if scale_pos in (2, 3, 6):
            # Glide from adjacent swara over the first 150ms (Meend / Jaru gamaka)
            prev_semi = raga.semitones[max(0, scale_pos - 1)]
            start_freq = tonic_hz * 2.0 * SEMITONE_RATIOS[prev_semi]
            glide_len = min(int(0.15 * sample_rate), note_samples)
            if glide_len > 1:
                glide_env = 0.5 * (1.0 - np.cos(np.pi * np.linspace(0, 1, glide_len)))
                freq_curve[:glide_len] = start_freq + (target_freq - start_freq) * glide_env

            # Add subtle Kampita oscillation (5.5 Hz pitch vibrato) on sustained Jiva swaras
            if note_dur >= 0.55:
                vib_depth = target_freq * 0.0085  # ~15 cents oscillation
                vib_ramp = np.clip((t_note - 0.15) / 0.25, 0.0, 1.0)
                freq_curve += vib_depth * vib_ramp * np.sin(2.0 * np.pi * 5.5 * t_note)

        # Integrate instantaneous frequency to phase so pitch glides remain click-free
        phase = 2.0 * np.pi * np.cumsum(freq_curve) / sample_rate
        note_wave = np.zeros(note_samples, dtype=np.float64)
        for h_num, h_weight in harmonic_weights:
            # Higher harmonics decay faster for natural acoustic pluck/breath feel
            h_decay = np.exp(-t_note * (0.6 * (h_num - 1)))
            note_wave += h_weight * h_decay * np.sin(h_num * phase)

        # ADSR Envelope to prevent clicks and shape attack/release
        attack_len = min(int(0.045 * sample_rate), note_samples // 3)
        release_len = min(int(0.09 * sample_rate), note_samples // 3)
        env = np.ones(note_samples, dtype=np.float64)
        if attack_len > 0:
            env[:attack_len] = np.linspace(0.0, 1.0, attack_len)
        if release_len > 0:
            env[-release_len:] = np.linspace(1.0, 0.0, release_len)

        melody[cursor:cursor + note_samples] += 0.34 * note_wave * env
        cursor += note_samples
        step += 1

    # 3. Stereo Mix + Optional Binaural Entrainment Layer
    left = drone + melody
    right = drone + melody

    mode = (binaural_mode or "none").lower().strip()
    if mode in ("gamma", "theta"):
        beat_hz = 40.0 if mode == "gamma" else 6.0
        carrier_hz = tonic_hz  # Anchor binaural carrier to user's chosen Shruti
        binaural_amp = 0.055
        left += binaural_amp * np.sin(2.0 * np.pi * carrier_hz * t_global)
        right += binaural_amp * np.sin(2.0 * np.pi * (carrier_hz + beat_hz) * t_global)

    # Master fade-in / fade-out (0.5s)
    fade_samples = min(int(0.5 * sample_rate), total_samples // 4)
    if fade_samples > 0:
        left[:fade_samples] *= np.linspace(0.0, 1.0, fade_samples)
        right[:fade_samples] *= np.linspace(0.0, 1.0, fade_samples)
        left[-fade_samples:] *= np.linspace(1.0, 0.0, fade_samples)
        right[-fade_samples:] *= np.linspace(1.0, 0.0, fade_samples)

    # Soft limiter & 16-bit PCM normalization
    peak = max(np.max(np.abs(left)), np.max(np.abs(right)), 1e-6)
    norm_factor = 0.88 / peak
    left_pcm = np.clip(left * norm_factor * 32767.0, -32768, 32767).astype(np.int16)
    right_pcm = np.clip(right * norm_factor * 32767.0, -32768, 32767).astype(np.int16)

    stereo_interleaved = np.empty((total_samples * 2,), dtype=np.int16)
    stereo_interleaved[0::2] = left_pcm
    stereo_interleaved[1::2] = right_pcm

    wav_buffer = io.BytesIO()
    with wave.open(wav_buffer, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)  # 16-bit
        wf.setframerate(sample_rate)
        wf.writeframes(stereo_interleaved.tobytes())

    return wav_buffer.getvalue(), raga
