"""
Katapayadi Sankhya & 72 Melakarta Raga Engine (v3)
Accurate phonetic parsing (ITRANS / Harvard-Kyoto / Devanagari),
Melakarta calculation, Swara mapping, and Web Audio frequency/MIDI synthesis data.
"""

import re
from typing import Dict, List, Tuple, Optional

# Katapayadi Consonant Mappings (Single & Conjunct Phonemes)
# Group 1 (Ka-varga): ka(1), kha(2), ga(3), gha(4), nga(5), ca(6), cha(7), ja(8), jha(9), nya(0)
# Group 2 (Ta-varga retroflex): Ta(1), Tha(2), Da(3), Dha(4), Na(5), ta(6), tha(7), da(8), dha(9), na(0)
# Group 3 (Pa-varga): pa(1), pha(2), ba(3), bha(4), ma(5)
# Group 4 (Ya-varga): ya(1), ra(2), la(3), va(4), sha(5), Sha(6), sa(7), ha(8), La(9)

PHONEME_MAP: List[Tuple[str, int, str]] = [
    # Aspirated & Retroflex / Palatal digraphs (match longest first)
    ("ksh", 6, "क्ष (kṣa -> 6)"),
    ("j~n", 0, "ज्ञ (jña -> 0)"),
    ("gny", 0, "ज्ञ (gña -> 0)"),
    ("kha", 2, "ख (kha -> 2)"),
    ("gha", 4, "घ (gha -> 4)"),
    ("nga", 5, "ङ (ṅa -> 5)"),
    ("cha", 7, "छ (cha -> 7)"),
    ("jha", 9, "झ (jha -> 9)"),
    ("nya", 0, "ञ (ña -> 0)"),
    ("Tha", 2, "ठ (ṭha -> 2)"),
    ("Dha", 4, "ढ (ḍha -> 4)"),
    ("tha", 7, "थ (tha -> 7)"),
    ("dha", 9, "ध (dha -> 9)"),
    ("pha", 2, "फ (pha -> 2)"),
    ("bha", 4, "भ (bha -> 4)"),
    ("sha", 5, "श (śa -> 5)"),
    ("Sha", 6, "ष (ṣa -> 6)"),
    ("sh", 5, "श (ś -> 5)"),
    ("Sh", 6, "ष (ṣ -> 6)"),
    ("kh", 2, "ख (kh -> 2)"),
    ("gh", 4, "घ (gh -> 4)"),
    ("ng", 5, "ङ (ṅ -> 5)"),
    ("ch", 7, "छ (ch -> 7)"),
    ("jh", 9, "झ (jh -> 9)"),
    ("ny", 0, "ञ (ñ -> 0)"),
    ("Th", 2, "ठ (ṭh -> 2)"),
    ("Dh", 4, "ढ (ḍh -> 4)"),
    ("th", 7, "थ (th -> 7)"),
    ("dh", 9, "ध (dh -> 9)"),
    ("ph", 2, "फ (ph -> 2)"),
    ("bh", 4, "भ (bh -> 4)"),
    # Single consonants (case-sensitive for retroflex T, D, N, L)
    ("k", 1, "क (ka -> 1)"),
    ("g", 3, "ग (ga -> 3)"),
    ("c", 6, "च (ca -> 6)"),
    ("j", 8, "ज (ja -> 8)"),
    ("T", 1, "ट (ṭa -> 1)"),
    ("D", 3, "ड (ḍa -> 3)"),
    ("N", 5, "ण (ṇa -> 5)"),
    ("t", 6, "त (ta -> 6)"),
    ("d", 8, "द (da -> 8)"),
    ("n", 0, "न (na -> 0)"),
    ("p", 1, "प (pa -> 1)"),
    ("b", 3, "ब (ba -> 3)"),
    ("m", 5, "म (ma -> 5)"),
    ("y", 1, "य (ya -> 1)"),
    ("r", 2, "र (ra -> 2)"),
    ("l", 3, "ल (la -> 3)"),
    ("v", 4, "व (va -> 4)"),
    ("w", 4, "व (va -> 4)"),
    ("s", 7, "स (sa -> 7)"),
    ("h", 8, "ह (ha -> 8)"),
    ("L", 9, "ळ (ḷa -> 9)"),
]

CHAKRA_NAMES = [
    "Indu", "Netra", "Agni", "Veda", "Bana", "Rutu",
    "Rishi", "Vasu", "Brahma", "Disi", "Rudra", "Aditya"
]

# Complete 72 Melakarta Ragas (1-indexed)
MELAKARTA_72: Dict[int, str] = {
    1: "Kanakangi", 2: "Ratnangi", 3: "Ganamurti", 4: "Vanaspati", 5: "Manavati", 6: "Tanarupi",
    7: "Senavati", 8: "Hanumatodi", 9: "Dhenuka", 10: "Natakapriya", 11: "Kokilapriya", 12: "Rupavati",
    13: "Gayakapriya", 14: "Vakulabharanam", 15: "Mayamalavagowla", 16: "Chakravakam", 17: "Suryakantam", 18: "Hatakambari",
    19: "Jhankaradhwani", 20: "Natabhairavi", 21: "Keeravani", 22: "Kharaharapriya", 23: "Gourimanohari", 24: "Varunapriya",
    25: "Mararanjani", 26: "Charukesi", 27: "Sarasangi", 28: "Harikambhoji", 29: "Dheerasankarabharanam", 30: "Naganandini",
    31: "Yagapriya", 32: "Ragavardhini", 33: "Gangeyabhushani", 34: "Vagadheeswari", 35: "Shulini", 36: "Chalanata",
    37: "Salagam", 38: "Jalarnavam", 39: "Jhalavarali", 40: "Navaneetam", 41: "Pavani", 42: "Raghupriya",
    43: "Gavambhodi", 44: "Bhavapriya", 45: "Shubhapantuvarali", 46: "Shadvidamargini", 47: "Suvarnangi", 48: "Divyamani",
    49: "Dhavalambari", 50: "Namanarayani", 51: "Kamavardhini", 52: "Ramapriya", 53: "Gamanashrama", 54: "Vishwambari",
    55: "Shamalangi", 56: "Shanmukhapriya", 57: "Simhendramadhyamam", 58: "Hemavati", 59: "Dharmavati", 60: "Neetimati",
    61: "Kantamani", 62: "Rishabhapriya", 63: "Latangi", 64: "Vachaspati", 65: "Mechakalyani", 66: "Chitrambari",
    67: "Sucharitra", 68: "Jyotiswarupini", 69: "Dhatuvardani", 70: "Nasikabhushani", 71: "Kosalam", 72: "Rasikapriya"
}

# Semitone offsets from Shadja (S = 0) for each Swara
SWARA_SEMITONES = {
    "S": 0,
    "R1": 1, "R2": 2, "R3": 3,
    "G1": 2, "G2": 3, "G3": 4,
    "M1": 5, "M2": 6,
    "P": 7,
    "D1": 8, "D2": 9, "D3": 10,
    "N1": 9, "N2": 10, "N3": 11,
    "S'": 12
}

# 6 Purvanga (R-G) combinations per Chakra
PURVANGA_RG = [
    ("R1", "G1"),  # Chakra 1, 7
    ("R1", "G2"),  # Chakra 2, 8
    ("R1", "G3"),  # Chakra 3, 9
    ("R2", "G2"),  # Chakra 4, 10
    ("R2", "G3"),  # Chakra 5, 11
    ("R3", "G3"),  # Chakra 6, 12
]

# 6 Uttaranga (D-N) combinations per Raga within Chakra
UTTARANGA_DN = [
    ("D1", "N1"),
    ("D1", "N2"),
    ("D1", "N3"),
    ("D2", "N2"),
    ("D2", "N3"),
    ("D3", "N3"),
]


def normalize_itrans(text: str) -> str:
    """Normalize common Sanskrit/Carnatic transliteration spellings for Katapayadi parsing."""
    s = text.strip()
    # Preserve retroflex capitals T, D, N, L, S(h) while normalizing common spellings
    s = re.sub(r"[^a-zA-Z~]", "", s)
    return s


def extract_syllables_and_digits(name: str) -> List[Dict]:
    """
    Extract syllables and their Katapayadi digits from a Raga name.
    Rule: Pure consonants (halanta/conjunct first members) are ignored;
    only the consonant immediately preceding a vowel carries the digit.
    Standalone initial vowels map to 0.
    """
    cleaned = normalize_itrans(name)
    vowels = set("aeiouAEIOU")
    i = 0
    n = len(cleaned)
    syllables = []

    while i < n:
        # Collect leading consonants before a vowel
        consonant_cluster = []
        while i < n and cleaned[i] not in vowels:
            matched = False
            for token, digit, label in PHONEME_MAP:
                if cleaned.startswith(token, i):
                    consonant_cluster.append((token, digit, label))
                    i += len(token)
                    matched = True
                    break
            if not matched:
                i += 1

        # Collect vowel nucleus
        vowel_str = ""
        while i < n and cleaned[i] in vowels:
            vowel_str += cleaned[i]
            i += 1

        if vowel_str:
            if consonant_cluster:
                # Katapayadi rule: last consonant before the vowel determines the digit
                last_token, digit, label = consonant_cluster[-1]
                raw_syl = "".join(c[0] for c in consonant_cluster) + vowel_str
                syllables.append({
                    "syllable": raw_syl,
                    "active_consonant": last_token,
                    "digit": digit,
                    "explanation": label
                })
            else:
                # Standalone vowel without preceding consonant -> 0
                syllables.append({
                    "syllable": vowel_str,
                    "active_consonant": "-",
                    "digit": 0,
                    "explanation": f"Vowel ({vowel_str} -> 0)"
                })

    return syllables


def compute_melakarta(raga_input: str, base_sa_hz: float = 261.63) -> Dict:
    """
    Compute the Melakarta number, Chakra, Swaras, and frequencies from a Raga name
    or direct Melakarta number (1-72).
    """
    raga_input = raga_input.strip()
    syllables = []
    raw_digits = []

    if raga_input.isdigit():
        mela_num = int(raga_input)
        if not (1 <= mela_num <= 72):
            raise ValueError("Melakarta number must be between 1 and 72.")
        raga_name = MELAKARTA_72[mela_num]
        syllables = extract_syllables_and_digits(raga_name)
        if len(syllables) >= 2:
            raw_digits = [syllables[0]["digit"], syllables[1]["digit"]]
    else:
        syllables = extract_syllables_and_digits(raga_input)
        if len(syllables) < 2:
            raise ValueError(f"Could not extract at least 2 syllables from '{raga_input}'.")
        d1 = syllables[0]["digit"]
        d2 = syllables[1]["digit"]
        raw_digits = [d1, d2]
        # Katapayadi reversal rule: (d1, d2) -> d2 * 10 + d1
        mela_num = d2 * 10 + d1
        if mela_num == 0:
            mela_num = 72
        if not (1 <= mela_num <= 72):
            raise ValueError(
                f"Computed Katapayadi number {mela_num} from '{raga_input}' is outside 1..72."
            )
        raga_name = MELAKARTA_72[mela_num]

    # Derive Chakra (1-12) and position within Chakra (1-6)
    chakra_index = (mela_num - 1) // 6  # 0 to 11
    pos_in_chakra = (mela_num - 1) % 6  # 0 to 5
    madhyama = "M1" if mela_num <= 36 else "M2"
    rg_pair = PURVANGA_RG[chakra_index % 6]
    dn_pair = UTTARANGA_DN[pos_in_chakra]

    arohanam = ["S", rg_pair[0], rg_pair[1], madhyama, "P", dn_pair[0], dn_pair[1], "S'"]
    avarohanam = list(reversed(arohanam))

    frequencies = [
        {
            "swara": sw,
            "semitones": SWARA_SEMITONES[sw],
            "hz": round(base_sa_hz * (2 ** (SWARA_SEMITONES[sw] / 12.0)), 2)
        }
        for sw in arohanam
    ]

    return {
        "input": raga_input,
        "melakarta_number": mela_num,
        "raga_name": raga_name,
        "chakra_number": chakra_index + 1,
        "chakra_name": CHAKRA_NAMES[chakra_index],
        "position_in_chakra": pos_in_chakra + 1,
        "madhyama": "Suddha Madhyama (M1)" if madhyama == "M1" else "Prati Madhyama (M2)",
        "syllables": syllables,
        "first_two_digits": raw_digits,
        "arohanam": arohanam,
        "avarohanam": avarohanam,
        "frequencies": frequencies,
        "base_sa_hz": base_sa_hz
    }


def list_all_melakartas() -> List[Dict]:
    """Return summary metadata for all 72 Melakarta ragas."""
    return [compute_melakarta(str(num)) for num in range(1, 73)]
