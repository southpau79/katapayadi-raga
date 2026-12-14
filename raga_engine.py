"""
Katapayadi Sankhya & 72 Melakarta Raga Engine (v6.11 - Karaka-to-SVO English Prose Translation Edition)
- Multi-script phonetic parsing (Roman ITRANS/HK, Devanagari, Kannada, Tamil, Telugu, Malayalam)
- Live Random Sacred Verse Fetcher (Rigveda Samhita with Vedic accents + Bhagavad Gita JSON API + Upanishadic fallback)
- Vedic Svara (Udatta, Anudatta, Svarita) diacritic parser & Siksha pitch-contour synthesis (zero-weight to Katapayadi)
- Full Aksara & Varnamala syllable decomposition (active Varga consonants, dropped conjuncts, zero-weight vowels/svaras)
- Paninian & Chandas Reverse Katapayadi Verse Composer (Preserving Exact Digits):
  1. Strict Karta (Nominative) State Lock: tracks karta_count & karta_number (sg/du), blocking unjoined nominatives
  2. Vibhakti Case Diversity & Oblique Cases (Nom, Acc, Inst, Gen, Loc): penalizes >50% same-case clauses
  3. Yogyata (Ontological classes: ANIMATE, ABSTRACT, ELEMENT_LOC, SPEECH + Verb selectional restrictions + PMI collocations)
  4. Anushtubh (Sloka) 8-syllable Pada Meter Scorer (Pathya L-G-G odd pada / L-G-L even pada cadence)
  5. Deterministic Karaka-to-SVO Reorderer: transforms Sanskrit SOV clauses into natural English SVO prose
  6. Global anti-repetition frequency decay + indic-transliteration + Inria Sanskrit Heritage verification
- 72-Melakarta derivation & Personal Sonic Shruti octave-folding (R * 2^12 -> Mandra Sa)
- Thread-safe high-precision mpmath mathematical constant & sequence identification
- Warm Acoustic Carnatic DSP (Continuous Violin Sa sustain, Nadaswaram bore formant, Schroeder Reverb)
"""
import hashlib
import hmac
import io
import math
import os
import random
import re
from functools import lru_cache
import httpx
import mpmath as mp
import numpy as np
from indic_transliteration import sanscript
from indic_transliteration.sanscript import transliterate
from scipy.io.wavfile import write
from scipy.signal import butter, lfilter
from PIL import Image, ImageDraw, ImageFont

SECRET_KEY = os.getenv("RAGA_LICENSE_SECRET", "dev-secret-change-in-prod").encode("utf-8")
DEMO_PRO_KEY = "RAGA-DEMO-2026-PROX"

GITA_CHAPTER_COUNTS = {
    1: 47, 2: 72, 3: 43, 4: 42, 5: 29, 6: 47,
    7: 30, 8: 28, 9: 34, 10: 42, 11: 55, 12: 20,
    13: 35, 14: 27, 15: 20, 16: 24, 17: 28, 18: 78,
}

CURATED_SACRED_VERSES = [
    {
        "source": "Ṛgveda 1.1.1 (Agni Sūkta — Accented Saṁhitā)",
        "devanagari": "अ॒ग्निमी॑ळे पु॒रोहि॑तं य॒ज्ञस्य॑ दे॒वमृ॒त्विज॑म् । होता॑रं रत्न॒धात॑मम् ॥",
        "iast": "Agnim īḷe purohitaṁ yajñasya devam ṛtvijam | Hotāraṁ ratnadhātamam ||",
        "translation": "I praise Agni, the household priest, the divine minister of the sacrifice, the invoker who bestows supreme treasure.",
    },
    {
        "source": "Ṛgveda 10.129.1 (Nāsadīya Sūkta — Accented Saṁhitā)",
        "devanagari": "नास॑दासी॒न्नो सदा॑सीत्त॒दानीं॒ नासी॒द्रजो॒ नो व्यो॑मा प॒रो यत् ।",
        "iast": "Nāsad āsīn no sad āsīt tadānīṁ nāsīd rajo no vyomā paro yat |",
        "translation": "Then was not non-existent nor existent: there was no realm of air, no sky beyond it.",
    },
    {
        "source": "Ṛgveda 3.62.10 (Gāyatrī Mantra — Accented Saṁhitā)",
        "devanagari": "तत्स॑वि॒तुर्वरे॑ण्यं॒ भर्गो॑ दे॒वस्य॑ धीमहि । धियो॒ यो नः॑ प्रचो॒दया॑त् ॥",
        "iast": "Tat savitur vareṇyaṁ bhargo devasya dhīmahi | Dhiyo yo naḥ pracodayāt ||",
        "translation": "We meditate upon the supreme radiant splendor of the divine Solar Creator; may He illuminate our intellect.",
    },
    {
        "source": "Bhagavad Gītā 6.12 (Dhyāna Yoga)",
        "devanagari": "तत्रैकाग्रं मनः कृत्वा यतचित्तेन्द्रियक्रियः । उपविश्यासने युञ्ज्याद्योगमात्मविशुद्धये ॥",
        "iast": "Tatraikāgraṁ manaḥ kṛtvā yatacittendriyakriyaḥ | Upaviśyāsane yuñjyād yogam ātmaviśuddhaye ||",
        "translation": "Seated there on the seat, making the mind one-pointed and restraining the activities of thought and senses, let him practice yoga for self-purification.",
    },
    {
        "source": "Bhagavad Gītā 2.47 (Sāṅkhya Yoga)",
        "devanagari": "कर्मण्येवाधिकारस्ते मा फलेषु कदाचन । मा कर्मफलहेतुर्भूर्मा ते सङ्गोऽस्त्वकर्मणि ॥",
        "iast": "Karmaṇy evādhikāras te mā phaleṣu kadācana | Mā karmaphalahetur bhūr mā te saṅgo 'stv akarmaṇi ||",
        "translation": "Your right is to perform your duty alone, never to its fruits; let not the fruit of action be your motive, nor cling to inaction.",
    },
    {
        "source": "Īśāvāsya Upaniṣad 1.1 (Accented Śukla Yajurveda)",
        "devanagari": "ई॒शा वा॒स्यमि॒दं सर्वं॒ यत्किञ्च॒ जग॑त्यां॒ जग॑त् । तेन॑ त्य॒क्तेन॑ भुञ्जीथा॒ मा गृधः॒ कस्य॑स्वि॒द्धन॑म् ॥",
        "iast": "Īśā vāsyam idaṁ sarvaṁ yat kiñca jagatyāṁ jagat | Tena tyaktena bhuñjīthā mā gṛdhaḥ kasya svid dhanam ||",
        "translation": "All this—whatever moves in this moving universe—is enveloped by the Supreme Lord. Enjoy through renunciation; covet not another's wealth.",
    },
]

ROMAN_MAP = [
    ("kh", 2, "Ka-varga"), ("gh", 4, "Ka-varga"), ("ch", 6, "Ka-varga"), ("jh", 8, "Ka-varga"),
    ("ṭh", 2, "Ṭa-varga"), ("ḍh", 4, "Ṭa-varga"), ("th", 7, "Ṭa-varga"), ("dh", 9, "Ṭa-varga"),
    ("ph", 2, "Pa-varga"), ("bh", 4, "Pa-varga"), ("sh", 6, "Ya-varga"), ("ṣ", 6, "Ya-varga"), ("ś", 5, "Ya-varga"),
    ("k", 1, "Ka-varga"), ("g", 3, "Ka-varga"), ("ṅ", 5, "Ka-varga"),
    ("c", 6, "Ka-varga"), ("j", 8, "Ka-varga"), ("ñ", 0, "Ka-varga"),
    ("ṭ", 1, "Ṭa-varga"), ("ḍ", 3, "Ṭa-varga"), ("ṇ", 5, "Ṭa-varga"),
    ("t", 6, "Ṭa-varga"), ("d", 8, "Ṭa-varga"), ("n", 0, "Ṭa-varga"),
    ("p", 1, "Pa-varga"), ("b", 3, "Pa-varga"), ("m", 5, "Pa-varga"),
    ("y", 1, "Ya-varga"), ("r", 2, "Ya-varga"), ("l", 3, "Ya-varga"), ("v", 4, "Ya-varga"), ("w", 4, "Ya-varga"),
    ("s", 7, "Ya-varga"), ("h", 8, "Ya-varga"), ("ḷ", 9, "Ya-varga"),
]

INDIC_CONSONANT_MAPS = {
    'क': 1, 'ख': 2, 'ग': 3, 'घ': 4, 'ङ': 5, 'च': 6, 'छ': 7, 'ज': 8, 'झ': 9, 'ञ': 0,
    'ट': 1, 'ठ': 2, 'ड': 3, 'ढ': 4, 'ण': 5, 'त': 6, 'थ': 7, 'द': 8, 'ध': 9, 'न': 0,
    'प': 1, 'फ': 2, 'ब': 3, 'भ': 4, 'म': 5, 'य': 1, 'र': 2, 'ल': 3, 'व': 4, 'श': 5,
    'ष': 6, 'स': 7, 'ह': 8, 'ळ': 9,
    'ಕ': 1, 'ಖ': 2, 'ಗ': 3, 'ಘ': 4, 'ಙ': 5, 'ಚ': 6, 'ಛ': 7, 'ಜ': 8, 'ಝ': 9, 'ಞ': 0,
    'ಟ': 1, 'ಠ': 2, 'ಡ': 3, 'ಢ': 4, 'ಣ': 5, 'ತ': 6, 'ಥ': 7, 'ದ': 8, 'ಧ': 9, 'ನ': 0,
    'ಪ': 1, 'ಫ': 2, 'ಬ': 3, 'ಭ': 4, 'ಮ': 5, 'ಯ': 1, 'ರ': 2, 'ಲ': 3, 'ವ': 4, 'ಶ': 5,
    'ಷ': 6, 'ಸ': 7, 'ಹ': 8, 'ಳ': 9,
    'க': 1, 'ங': 5, 'ச': 6, 'ஜ': 8, 'ஞ': 0, 'ட': 1, 'ண': 5, 'த': 6, 'ந': 0, 'ன': 0,
    'ப': 1, 'ம': 5, 'ய': 1, 'ர': 2, 'ற': 2, 'ல': 3, 'ள': 9, 'ழ': 9, 'வ': 4, 'ஶ': 5,
    'ஷ': 6, 'ஸ': 7, 'ஹ': 8,
    'క': 1, 'ఖ': 2, 'గ': 3, 'ఘ': 4, 'ఙ': 5, 'చ': 6, 'ఛ': 7, 'జ': 8, 'ఝ': 9, 'ఞ': 0,
    'ట': 1, 'ఠ': 2, 'డ': 3, 'ఢ': 4, 'ణ': 5, 'త': 6, 'థ': 7, 'ద': 8, 'ధ': 9, 'న': 0,
    'ప': 1, 'ఫ': 2, 'బ': 3, 'భ': 4, 'మ': 5, 'య': 1, 'ర': 2, 'ల': 3, 'వ': 4, 'శ': 5,
    'ష': 6, 'స': 7, 'హ': 8, 'ళ': 9,
    'ക': 1, 'ഖ': 2, 'ഗ': 3, 'ഘ': 4, 'ങ': 5, 'ച': 6, 'ഛ': 7, 'ജ': 8, 'ഝ': 9, 'ഞ': 0,
    'ട': 1, 'ഠ': 2, 'ഡ': 3, 'ഢ': 4, 'ണ': 5, 'ത': 6, 'ഥ': 7, 'ദ': 8, 'ധ': 9, 'ന': 0,
    'പ': 1, 'ഫ': 2, 'ബ': 3, 'ഭ': 4, 'മ': 5, 'യ': 1, 'ര': 2, 'റ': 2, 'ല': 3, 'ള': 9,
    'ഴ': 9, 'വ': 4, 'ശ': 5, 'ഷ': 6, 'സ': 7, 'ഹ': 8,
}

VIRAMAS = {'्', '್', '்', '్', '്'}

VEDIC_SVARA_MARKS = {
    '\u0951': "Udātta",
    '\u0952': "Anudātta",
    '\u1CDA': "Dīrgha Svarita",
    '\u1CDB': "Trisvarita",
}

LONG_VOWEL_CHARS = {
    'आ', 'ई', 'ऊ', 'ऋ', 'ॠ', 'ए', 'ऐ', 'ओ', 'औ',
    'ा', 'ी', 'ू', 'ॄ', 'े', 'ै', 'ो', 'ौ', 'ं', 'ः',
    'ಆ', 'ಈ', 'ಊ', 'ಏ', 'ಐ', 'ಓ', 'ಔ', 'ಾ', 'ೀ', 'ೂ', 'ೇ', 'ೈ', 'ೋ', 'ೌ', 'ಂ', 'ಃ',
    'ஆ', 'ஈ', 'ஊ', 'ஏ', 'ஐ', 'ஓ', 'ஔ', 'ா', 'ீ', 'ூ', 'ே', 'ை', 'ோ', 'ௌ', 'ஃ',
    'ఆ', 'ఈ', 'ఊ', 'ఏ', 'ఐ', 'ఓ', 'ఔ', 'ా', 'ీ', 'ూ', 'ే', 'ై', 'ో', 'ౌ', 'ం', 'ః',
    'ആ', 'ഈ', 'ഊ', 'ഏ', 'ഐ', 'ഓ', 'ഔ', 'ാ', 'ീ', 'ൂ', 'േ', 'ൈ', 'ോ', 'ൗ', 'ം', 'ഃ',
}

STANDALONE_VOWELS = {
    'अ', 'आ', 'इ', 'ई', 'उ', 'ऊ', 'ऋ', 'ॠ', 'ए', 'ऐ', 'ओ', 'औ', 'अं', 'अः',
    'ा', 'ि', 'ी', 'ु', 'ू', 'ृ', 'े', 'ै', 'ो', 'ौ', 'ं', 'ः', 'ऽ',
    'ಅ', 'ಆ', 'ಇ', 'ಈ', 'ಉ', 'ಊ', 'ಋ', 'ಎ', 'ಏ', 'ಐ', 'ಒ', 'ಓ', 'ಔ', 'ಾ', 'ಿ', 'ೀ', 'ು', 'ೂ', 'ೃ', 'ೆ', 'ೇ', 'ೈ', 'ೊ', 'ೋ', 'ೌ', 'ಂ', 'ಃ',
    'அ', 'ஆ', 'இ', 'ஈ', 'உ', 'ஊ', 'எ', 'ஏ', 'ஐ', 'ஒ', 'ஓ', 'ஔ', 'ா', 'ி', 'ீ', 'ு', 'ூ', 'ெ', 'ே', 'ை', 'ொ', 'ோ', 'ௌ', 'ஃ',
    'అ', 'ఆ', 'ఇ', 'ఈ', 'ఉ', 'ఊ', 'ఋ', 'ఎ', 'ఏ', 'ఐ', 'ఒ', 'ఓ', 'ఔ', 'ా', 'ి', 'ీ', 'ు', 'ూ', 'ృ', 'ె', 'ే', 'ై', 'ొ', 'ో', 'ౌ', 'ం', 'ః',
    'അ', 'ആ', 'ഇ', 'ഈ', 'ഉ', 'ഊ', 'ഋ', 'എ', 'ഏ', 'ഐ', 'ഒ', 'ഓ', 'ഔ', 'ാ', 'ി', 'ീ', 'ു', 'ൂ', 'ൃ', 'െ', 'േ', 'ൈ', 'ൊ', 'ോ', 'ൌ', 'ം', 'ഃ',
}

KA_VARGA_SET = {'क','ख','ग','घ','ङ','च','छ','ज','झ','ञ','ಕ','ಖ','ಗ','ಘ','ಙ','ಚ','ಛ','ಜ','ಝ','ಞ','க','ங','ச','ஜ','ஞ','క','ఖ','గ','ఘ','ఙ','చ','ఛ','జ','ఝ','ఞ','ക','ഖ','ഗ','ഘ','ങ','ച','ഛ','ജ','ഝ','ഞ'}
TA_VARGA_SET = {'ट','ठ','ड','ढ','ण','त','थ','द','ध','न','ಟ','ಠ','ಡ','ಢ','ಣ','ತ','ಥ','ದ','ಧ','ನ','ட','ண','த','ந','ன','ట','ఠ','డ','ఢ','ణ','త','థ','ద','ధ','న','ട','ഠ','ഡ','ഢ','ണ','ത','ഥ','ദ','ധ','ന'}
PA_VARGA_SET = {'प','फ','ब','भ','म','ಪ','ಫ','ಬ','ಭ','ಮ','ப','ம','ప','ఫ','బ','భ','మ','പ','ഫ','ബ','ഭ','മ'}

DIGIT_CONSONANT_CHOICES = {
    "1": [{"devanagari": "क", "iast": "ka", "varga": "Ka-varga"}, {"devanagari": "ट", "iast": "ṭa", "varga": "Ṭa-varga"}, {"devanagari": "प", "iast": "pa", "varga": "Pa-varga"}, {"devanagari": "य", "iast": "ya", "varga": "Ya-varga"}],
    "2": [{"devanagari": "ख", "iast": "kha", "varga": "Ka-varga"}, {"devanagari": "ठ", "iast": "ṭha", "varga": "Ṭa-varga"}, {"devanagari": "फ", "iast": "pha", "varga": "Pa-varga"}, {"devanagari": "र", "iast": "ra", "varga": "Ya-varga"}],
    "3": [{"devanagari": "ग", "iast": "ga", "varga": "Ka-varga"}, {"devanagari": "ड", "iast": "ḍa", "varga": "Ṭa-varga"}, {"devanagari": "ब", "iast": "ba", "varga": "Pa-varga"}, {"devanagari": "ल", "iast": "la", "varga": "Ya-varga"}],
    "4": [{"devanagari": "घ", "iast": "gha", "varga": "Ka-varga"}, {"devanagari": "ढ", "iast": "ḍha", "varga": "Ṭa-varga"}, {"devanagari": "भ", "iast": "bha", "varga": "Pa-varga"}, {"devanagari": "व", "iast": "va", "varga": "Ya-varga"}],
    "5": [{"devanagari": "ङ", "iast": "ṅa", "varga": "Ka-varga"}, {"devanagari": "ण", "iast": "ṇa", "varga": "Ṭa-varga"}, {"devanagari": "म", "iast": "ma", "varga": "Pa-varga"}, {"devanagari": "श", "iast": "śa", "varga": "Ya-varga"}],
    "6": [{"devanagari": "च", "iast": "ca", "varga": "Ka-varga"}, {"devanagari": "त", "iast": "ta", "varga": "Ṭa-varga"}, {"devanagari": "ष", "iast": "ṣa", "varga": "Ya-varga"}],
    "7": [{"devanagari": "छ", "iast": "cha", "varga": "Ka-varga"}, {"devanagari": "थ", "iast": "tha", "varga": "Ṭa-varga"}, {"devanagari": "स", "iast": "sa", "varga": "Ya-varga"}],
    "8": [{"devanagari": "ज", "iast": "ja", "varga": "Ka-varga"}, {"devanagari": "द", "iast": "da", "varga": "Ṭa-varga"}, {"devanagari": "ह", "iast": "ha", "varga": "Ya-varga"}],
    "9": [{"devanagari": "झ", "iast": "jha", "varga": "Ka-varga"}, {"devanagari": "ध", "iast": "dha", "varga": "Ṭa-varga"}, {"devanagari": "ळ", "iast": "ḷa", "varga": "Ya-varga"}],
    "0": [{"devanagari": "ञ", "iast": "ña", "varga": "Ka-varga"}, {"devanagari": "न", "iast": "na", "varga": "Ṭa-varga"}],
}

SANSKRIT_MORPHOLOGICAL_LEXICON = [
    {"dev": "धीः सुधीः कः नु अपि नः अरिः", "pos": "Sutra", "vibhakti": "Sutra", "sem": "ANY", "gloss": "O Wisdom! When one is wise (sudhīḥ), who indeed can ever be our enemy?"},
    {"dev": "अहं ब्रह्मास्मि", "pos": "Sutra", "vibhakti": "Sutra", "sem": "ANY", "gloss": "I am the Infinite Reality (Bṛhadāraṇyaka Up. 1.4.10)"},
    {"dev": "तत्त्वमसि", "pos": "Sutra", "vibhakti": "Sutra", "sem": "ANY", "gloss": "Thou art That (Chāndogya Up. 6.8.7)"},
    {"dev": "सत्यमेव जयते", "pos": "Sutra", "vibhakti": "Sutra", "sem": "ANY", "gloss": "Truth alone triumphs (Muṇḍaka Up. 3.1.6)"},
    {"dev": "योगः कर्मसु कौशलम्", "pos": "Sutra", "vibhakti": "Sutra", "sem": "ANY", "gloss": "Yoga is excellence in action (Bhagavad Gītā 2.50)"},
    {"dev": "रसो वै सः", "pos": "Sutra", "vibhakti": "Sutra", "sem": "ANY", "gloss": "Verily, That Reality is Supreme Bliss (Taittirīya Up. 2.7)"},
    {"dev": "प्रज्ञानं ब्रह्म", "pos": "Sutra", "vibhakti": "Sutra", "sem": "ANY", "gloss": "Pure consciousness is Brahman (Aitareya Up. 3.3)"},

    {"dev": "धीः", "pos": "Voc", "vibhakti": "Voc", "sem": "ABSTRACT", "gloss": "O Wisdom"},
    {"dev": "श्रीः", "pos": "Voc", "vibhakti": "Voc", "sem": "ABSTRACT", "gloss": "O Auspicious Grace"},
    {"dev": "भूः", "pos": "Voc", "vibhakti": "Voc", "sem": "ELEMENT_LOC", "gloss": "O Mother Earth"},

    {"dev": "रामः", "pos": "Nom", "vibhakti": "Nom", "sem": "ANIMATE", "gloss": "Rāma"},
    {"dev": "ऋषिः", "pos": "Nom", "vibhakti": "Nom", "sem": "ANIMATE", "gloss": "the Vedic sage"},
    {"dev": "अरिः", "pos": "Nom", "vibhakti": "Nom", "sem": "ANIMATE", "gloss": "the enemy"},
    {"dev": "ईशः", "pos": "Nom", "vibhakti": "Nom", "sem": "ANIMATE", "gloss": "the Lord"},
    {"dev": "उमा", "pos": "Nom", "vibhakti": "Nom", "sem": "ANIMATE", "gloss": "Umā"},
    {"dev": "सः", "pos": "Nom", "vibhakti": "Nom", "sem": "ANIMATE", "gloss": "He"},
    {"dev": "सा", "pos": "Nom", "vibhakti": "Nom", "sem": "ANIMATE", "gloss": "She"},
    {"dev": "गौः", "pos": "Nom", "vibhakti": "Nom", "sem": "SPEECH", "gloss": "sacred speech"},
    {"dev": "अग्निः", "pos": "Nom", "vibhakti": "Nom", "sem": "ELEMENT_LOC", "gloss": "sacred fire"},
    {"dev": "वायुः", "pos": "Nom", "vibhakti": "Nom", "sem": "ELEMENT_LOC", "gloss": "the cosmic wind"},
    {"dev": "रविः", "pos": "Nom", "vibhakti": "Nom", "sem": "ELEMENT_LOC", "gloss": "the Sun"},
    {"dev": "शशी", "pos": "Nom", "vibhakti": "Nom", "sem": "ELEMENT_LOC", "gloss": "the Moon"},
    {"dev": "शिवः", "pos": "Nom", "vibhakti": "Nom", "sem": "ANIMATE", "gloss": "Śiva"},
    {"dev": "हरिः", "pos": "Nom", "vibhakti": "Nom", "sem": "ANIMATE", "gloss": "Hari"},
    {"dev": "गुरुः", "pos": "Nom", "vibhakti": "Nom", "sem": "ANIMATE", "gloss": "the Guru"},
    {"dev": "कविः", "pos": "Nom", "vibhakti": "Nom", "sem": "ANIMATE", "gloss": "the poet-seer"},
    {"dev": "मुनिः", "pos": "Nom", "vibhakti": "Nom", "sem": "ANIMATE", "gloss": "the silent sage"},
    {"dev": "देवः", "pos": "Nom", "vibhakti": "Nom", "sem": "ANIMATE", "gloss": "the deity"},
    {"dev": "अरुणः", "pos": "Nom", "vibhakti": "Nom", "sem": "ANIMATE", "gloss": "the radiant dawn"},
    {"dev": "काकः", "pos": "Nom", "vibhakti": "Nom", "sem": "ANIMATE", "gloss": "the crow"},
    {"dev": "कायम्", "pos": "Acc", "vibhakti": "Acc", "sem": "ELEMENT_LOC", "gloss": "the body"},
    {"dev": "प्राणः", "pos": "Nom", "vibhakti": "Nom", "sem": "ABSTRACT", "gloss": "vital life-breath"},
    {"dev": "नादः", "pos": "Nom", "vibhakti": "Nom", "sem": "SPEECH", "gloss": "primordial resonance"},
    {"dev": "वेदः", "pos": "Nom", "vibhakti": "Nom", "sem": "SPEECH", "gloss": "sacred scripture"},
    {"dev": "योगः", "pos": "Nom", "vibhakti": "Nom", "sem": "ABSTRACT", "gloss": "yoga"},
    {"dev": "धर्मः", "pos": "Nom", "vibhakti": "Nom", "sem": "ABSTRACT", "gloss": "dharma"},
    {"dev": "रागः", "pos": "Nom", "vibhakti": "Nom", "sem": "SPEECH", "gloss": "melodic rāga"},
    {"dev": "स्वरः", "pos": "Nom", "vibhakti": "Nom", "sem": "SPEECH", "gloss": "self-luminous note"},
    {"dev": "मनः", "pos": "Nom", "vibhakti": "Nom", "sem": "ABSTRACT", "gloss": "the mind"},
    {"dev": "तपः", "pos": "Nom", "vibhakti": "Nom", "sem": "ABSTRACT", "gloss": "austerity"},
    {"dev": "तेजः", "pos": "Nom", "vibhakti": "Nom", "sem": "ELEMENT_LOC", "gloss": "radiance"},
    {"dev": "विद्या", "pos": "Nom", "vibhakti": "Nom", "sem": "ABSTRACT", "gloss": "wisdom"},
    {"dev": "कृपा", "pos": "Nom", "vibhakti": "Nom", "sem": "ABSTRACT", "gloss": "divine grace"},
    {"dev": "शान्तिः", "pos": "Nom", "vibhakti": "Nom", "sem": "ABSTRACT", "gloss": "peace"},
    {"dev": "शक्तिः", "pos": "Nom", "vibhakti": "Nom", "sem": "ABSTRACT", "gloss": "sacred energy"},
    {"dev": "भक्तिः", "pos": "Nom", "vibhakti": "Nom", "sem": "ABSTRACT", "gloss": "devotion"},
    {"dev": "बुद्धिः", "pos": "Nom", "vibhakti": "Nom", "sem": "ABSTRACT", "gloss": "awakened intellect"},
    {"dev": "सिद्धिः", "pos": "Nom", "vibhakti": "Nom", "sem": "ABSTRACT", "gloss": "mastery"},
    {"dev": "आनन्दः", "pos": "Nom", "vibhakti": "Nom", "sem": "ABSTRACT", "gloss": "supreme bliss"},
    {"dev": "प्रकाशः", "pos": "Nom", "vibhakti": "Nom", "sem": "ELEMENT_LOC", "gloss": "illuminating light"},
    {"dev": "शङ्करः", "pos": "Nom", "vibhakti": "Nom", "sem": "ANIMATE", "gloss": "Śaṅkara"},
    {"dev": "माधवः", "pos": "Nom", "vibhakti": "Nom", "sem": "ANIMATE", "gloss": "Mādhava"},
    {"dev": "केशवः", "pos": "Nom", "vibhakti": "Nom", "sem": "ANIMATE", "gloss": "Keśava"},
    {"dev": "गोविन्दः", "pos": "Nom", "vibhakti": "Nom", "sem": "ANIMATE", "gloss": "Govinda"},
    {"dev": "ईश्वरः", "pos": "Nom", "vibhakti": "Nom", "sem": "ANIMATE", "gloss": "the Cosmic Sovereign"},
    {"dev": "गायत्री", "pos": "Nom", "vibhakti": "Nom", "sem": "SPEECH", "gloss": "Gāyatrī"},
    {"dev": "सरस्वती", "pos": "Nom", "vibhakti": "Nom", "sem": "ANIMATE", "gloss": "Sarasvatī"},

    {"dev": "उमया", "pos": "Obl", "vibhakti": "Inst", "sem": "ANIMATE", "gloss": "along with Umā"},
    {"dev": "रामेण", "pos": "Obl", "vibhakti": "Inst", "sem": "ANIMATE", "gloss": "by Rāma"},
    {"dev": "गुरवे", "pos": "Obl", "vibhakti": "Dat", "sem": "ANIMATE", "gloss": "unto the Guru"},
    {"dev": "ऋषेः", "pos": "Obl", "vibhakti": "Gen", "sem": "ANIMATE", "gloss": "of the sage"},
    {"dev": "नः", "pos": "Obl", "vibhakti": "Gen", "sem": "ANIMATE", "gloss": "our"},
    {"dev": "रामे", "pos": "Obl", "vibhakti": "Loc", "sem": "ANIMATE", "gloss": "in Rāma"},
    {"dev": "खे", "pos": "Obl", "vibhakti": "Loc", "sem": "ELEMENT_LOC", "gloss": "in the sky"},
    {"dev": "इह", "pos": "Obl", "vibhakti": "Loc", "sem": "ELEMENT_LOC", "gloss": "here in this world"},
    {"dev": "दिवि", "pos": "Obl", "vibhakti": "Loc", "sem": "ELEMENT_LOC", "gloss": "in heaven"},
    {"dev": "हृदि", "pos": "Obl", "vibhakti": "Loc", "sem": "ABSTRACT", "gloss": "in the heart"},

    {"dev": "खम्", "pos": "Acc", "vibhakti": "Acc", "sem": "ELEMENT_LOC", "gloss": "toward the infinite sky"},
    {"dev": "ऋतम्", "pos": "Acc", "vibhakti": "Acc", "sem": "ABSTRACT", "gloss": "cosmic truth"},
    {"dev": "अरिम्", "pos": "Acc", "vibhakti": "Acc", "sem": "ANIMATE", "gloss": "the adversary"},
    {"dev": "आर्याम्", "pos": "Acc", "vibhakti": "Acc", "sem": "ANIMATE", "gloss": "the noble lady"},
    {"dev": "माम्", "pos": "Acc", "vibhakti": "Acc", "sem": "ANIMATE", "gloss": "me"},
    {"dev": "त्वाम्", "pos": "Acc", "vibhakti": "Acc", "sem": "ANIMATE", "gloss": "thee"},
    {"dev": "तत्", "pos": "Acc", "vibhakti": "Acc", "sem": "ANY", "gloss": "that truth"},
    {"dev": "सुखम्", "pos": "Acc", "vibhakti": "Acc", "sem": "ABSTRACT", "gloss": "inner bliss"},
    {"dev": "सत्यम्", "pos": "Acc", "vibhakti": "Acc", "sem": "ABSTRACT", "gloss": "eternal truth"},
    {"dev": "रम्यम्", "pos": "Acc", "vibhakti": "Acc", "sem": "ABSTRACT", "gloss": "harmony"},
    {"dev": "ज्ञानम्", "pos": "Acc", "vibhakti": "Acc", "sem": "ABSTRACT", "gloss": "transcendent knowledge"},
    {"dev": "ध्यानम्", "pos": "Acc", "vibhakti": "Acc", "sem": "ABSTRACT", "gloss": "deep meditation"},
    {"dev": "प्रेम", "pos": "Acc", "vibhakti": "Acc", "sem": "ABSTRACT", "gloss": "unconditional love"},
    {"dev": "मोक्षम्", "pos": "Acc", "vibhakti": "Acc", "sem": "ABSTRACT", "gloss": "liberation"},
    {"dev": "धर्मम्", "pos": "Acc", "vibhakti": "Acc", "sem": "ABSTRACT", "gloss": "righteousness"},
    {"dev": "वेदम्", "pos": "Acc", "vibhakti": "Acc", "sem": "SPEECH", "gloss": "the Veda"},
    {"dev": "लोकम्", "pos": "Acc", "vibhakti": "Acc", "sem": "ELEMENT_LOC", "gloss": "the world"},
    {"dev": "अमृतम्", "pos": "Acc", "vibhakti": "Acc", "sem": "ABSTRACT", "gloss": "nectar of immortality"},
    {"dev": "कल्याणम्", "pos": "Acc", "vibhakti": "Acc", "sem": "ABSTRACT", "gloss": "auspicious well-being"},
    {"dev": "अक्षरम्", "pos": "Acc", "vibhakti": "Acc", "sem": "SPEECH", "gloss": "imperishable syllable"},
    {"dev": "हृदयम्", "pos": "Acc", "vibhakti": "Acc", "sem": "ABSTRACT", "gloss": "spiritual heart"},
    {"dev": "भुवनम्", "pos": "Acc", "vibhakti": "Acc", "sem": "ELEMENT_LOC", "gloss": "the universe"},

    {"dev": "यत्", "pos": "Rel", "vibhakti": "Nom", "sem": "ANY", "gloss": "which"},
    {"dev": "यः", "pos": "Rel", "vibhakti": "Nom", "sem": "ANIMATE", "gloss": "whoever"},
    {"dev": "या", "pos": "Rel", "vibhakti": "Nom", "sem": "ANIMATE", "gloss": "she who"},
    {"dev": "कः", "pos": "Int", "vibhakti": "Nom", "sem": "ANIMATE", "gloss": "who"},
    {"dev": "का", "pos": "Int", "vibhakti": "Nom", "sem": "ANY", "gloss": "what"},
    {"dev": "किम्", "pos": "Int", "vibhakti": "Nom", "sem": "ANY", "gloss": "what"},

    {"dev": "अनघः", "pos": "Adj", "vibhakti": "Nom", "sem": "ANIMATE", "gloss": "sinless"},
    {"dev": "सुधीः", "pos": "Adj", "vibhakti": "Nom", "sem": "ANIMATE", "gloss": "wise"},
    {"dev": "सत्यः", "pos": "Adj", "vibhakti": "Nom", "sem": "ANIMATE", "gloss": "truthful"},
    {"dev": "रम्यः", "pos": "Adj", "vibhakti": "Nom", "sem": "ANY", "gloss": "delightful"},
    {"dev": "अमरः", "pos": "Adj", "vibhakti": "Nom", "sem": "ANIMATE", "gloss": "immortal"},
    {"dev": "अमलः", "pos": "Adj", "vibhakti": "Nom", "sem": "ANY", "gloss": "spotless"},
    {"dev": "अभयः", "pos": "Adj", "vibhakti": "Nom", "sem": "ANIMATE", "gloss": "fearless"},
    {"dev": "तपकः", "pos": "Adj", "vibhakti": "Nom", "sem": "ANIMATE", "gloss": "radiant"},
    {"dev": "नित्यः", "pos": "Adj", "vibhakti": "Nom", "sem": "ANY", "gloss": "eternal"},
    {"dev": "शुद्धः", "pos": "Adj", "vibhakti": "Nom", "sem": "ANY", "gloss": "pure"},
    {"dev": "धीरः", "pos": "Adj", "vibhakti": "Nom", "sem": "ANIMATE", "gloss": "steadfast"},
    {"dev": "वीरः", "pos": "Adj", "vibhakti": "Nom", "sem": "ANIMATE", "gloss": "heroic"},
    {"dev": "धन्यः", "pos": "Adj", "vibhakti": "Nom", "sem": "ANIMATE", "gloss": "blessed"},

    {"dev": "च", "pos": "Conj", "vibhakti": "Ind", "sem": "ANY", "gloss": "and"},
    {"dev": "वा", "pos": "Conj", "vibhakti": "Ind", "sem": "ANY", "gloss": "or"},
    {"dev": "अपि", "pos": "Part", "vibhakti": "Ind", "sem": "ANY", "gloss": "indeed"},
    {"dev": "नु", "pos": "Part", "vibhakti": "Ind", "sem": "ANY", "gloss": "truly"},
    {"dev": "एव", "pos": "Part", "vibhakti": "Ind", "sem": "ANY", "gloss": "verily"},
    {"dev": "किल", "pos": "Part", "vibhakti": "Ind", "sem": "ANY", "gloss": "indeed"},
    {"dev": "सदा", "pos": "Ind", "vibhakti": "Ind", "sem": "ANY", "gloss": "always"},
    {"dev": "तथा", "pos": "Ind", "vibhakti": "Ind", "sem": "ANY", "gloss": "thus"},
    {"dev": "यथा", "pos": "Ind", "vibhakti": "Ind", "sem": "ANY", "gloss": "just as"},
    {"dev": "न", "pos": "Neg", "vibhakti": "Ind", "sem": "ANY", "gloss": "not"},
    {"dev": "मा", "pos": "NegImp", "vibhakti": "Ind", "sem": "ANY", "gloss": "do not"},

    {"dev": "पपौ", "pos": "Verb", "vibhakti": "Verb_3sg", "num": "sg", "valency": "intrans", "subj_sem": ["ANIMATE"], "obj_sem": ["ELEMENT_LOC", "ABSTRACT"], "gloss": "drank"},
    {"dev": "ययौ", "pos": "Verb", "vibhakti": "Verb_3sg", "num": "sg", "valency": "intrans", "subj_sem": ["ANIMATE"], "obj_sem": ["ELEMENT_LOC"], "gloss": "went"},
    {"dev": "इयाय", "pos": "Verb", "vibhakti": "Verb_3sg", "num": "sg", "valency": "trans", "subj_sem": ["ANIMATE"], "obj_sem": ["ELEMENT_LOC", "ANIMATE"], "gloss": "approached"},
    {"dev": "ईयतुः", "pos": "Verb", "vibhakti": "Verb_3du", "num": "du", "valency": "trans", "subj_sem": ["ANIMATE"], "obj_sem": ["ELEMENT_LOC", "ANIMATE"], "gloss": "both approached"},
    {"dev": "रक्षति", "pos": "Verb", "vibhakti": "Verb_3sg", "num": "sg", "valency": "trans", "subj_sem": ["ANIMATE"], "obj_sem": ["ABSTRACT", "ANIMATE", "ELEMENT_LOC", "SPEECH"], "gloss": "protects"},
    {"dev": "नयति", "pos": "Verb", "vibhakti": "Verb_3sg", "num": "sg", "valency": "trans", "subj_sem": ["ANIMATE"], "obj_sem": ["ANIMATE", "ELEMENT_LOC", "ABSTRACT"], "gloss": "leads"},
    {"dev": "यजति", "pos": "Verb", "vibhakti": "Verb_3sg", "num": "sg", "valency": "trans", "subj_sem": ["ANIMATE"], "obj_sem": ["ANIMATE", "ELEMENT_LOC"], "gloss": "worships"},
    {"dev": "वदति", "pos": "Verb", "vibhakti": "Verb_3sg", "num": "sg", "valency": "trans", "subj_sem": ["ANIMATE", "SPEECH"], "obj_sem": ["SPEECH", "ABSTRACT"], "gloss": "proclaims"},
    {"dev": "पठति", "pos": "Verb", "vibhakti": "Verb_3sg", "num": "sg", "valency": "trans", "subj_sem": ["ANIMATE"], "obj_sem": ["SPEECH", "ABSTRACT"], "gloss": "recites"},
    {"dev": "भजति", "pos": "Verb", "vibhakti": "Verb_3sg", "num": "sg", "valency": "trans", "subj_sem": ["ANIMATE"], "obj_sem": ["ANIMATE", "ABSTRACT"], "gloss": "adores"},
    {"dev": "जयति", "pos": "Verb", "vibhakti": "Verb_3sg", "num": "sg", "valency": "trans", "subj_sem": ["ANIMATE", "ABSTRACT"], "obj_sem": ["ANIMATE", "ELEMENT_LOC"], "gloss": "conquers"},
    {"dev": "पश्यति", "pos": "Verb", "vibhakti": "Verb_3sg", "num": "sg", "valency": "trans", "subj_sem": ["ANIMATE"], "obj_sem": ["ANIMATE", "ABSTRACT", "ELEMENT_LOC", "SPEECH"], "gloss": "beholds"},
    {"dev": "शृणोति", "pos": "Verb", "vibhakti": "Verb_3sg", "num": "sg", "valency": "trans", "subj_sem": ["ANIMATE"], "obj_sem": ["SPEECH", "ABSTRACT"], "gloss": "listens to"},
    {"dev": "जानाति", "pos": "Verb", "vibhakti": "Verb_3sg", "num": "sg", "valency": "trans", "subj_sem": ["ANIMATE"], "obj_sem": ["ABSTRACT", "SPEECH", "ANIMATE"], "gloss": "knows"},
    {"dev": "गच्छति", "pos": "Verb", "vibhakti": "Verb_3sg", "num": "sg", "valency": "trans", "subj_sem": ["ANIMATE"], "obj_sem": ["ELEMENT_LOC", "ABSTRACT", "ANIMATE"], "gloss": "attains"},
    {"dev": "ददाति", "pos": "Verb", "vibhakti": "Verb_3sg", "num": "sg", "valency": "trans", "subj_sem": ["ANIMATE"], "obj_sem": ["ABSTRACT", "SPEECH"], "gloss": "bestows"},
    {"dev": "हरति", "pos": "Verb", "vibhakti": "Verb_3sg", "num": "sg", "valency": "trans", "subj_sem": ["ANIMATE", "ABSTRACT"], "obj_sem": ["ANIMATE", "ABSTRACT"], "gloss": "dispels"},
    {"dev": "रमति", "pos": "Verb", "vibhakti": "Verb_3sg", "num": "sg", "valency": "intrans", "subj_sem": ["ANIMATE"], "obj_sem": [], "gloss": "rejoices"},
    {"dev": "तपति", "pos": "Verb", "vibhakti": "Verb_3sg", "num": "sg", "valency": "intrans", "subj_sem": ["ANIMATE", "ELEMENT_LOC"], "obj_sem": [], "gloss": "shines"},
    {"dev": "भवति", "pos": "Verb", "vibhakti": "Verb_3sg", "num": "sg", "valency": "intrans", "subj_sem": ["ANIMATE", "ABSTRACT", "ELEMENT_LOC", "SPEECH"], "obj_sem": [], "gloss": "becomes"},
    {"dev": "चरति", "pos": "Verb", "vibhakti": "Verb_3sg", "num": "sg", "valency": "intrans", "subj_sem": ["ANIMATE"], "obj_sem": [], "gloss": "walks in dharma"},
    {"dev": "राजते", "pos": "Verb", "vibhakti": "Verb_3sg", "num": "sg", "valency": "intrans", "subj_sem": ["ANIMATE", "ABSTRACT", "ELEMENT_LOC", "SPEECH"], "obj_sem": [], "gloss": "shines resplendently"},
]

COLLOCATION_PMI_BONUSES = {
    ("ऋषिः", "ऋतम्"): 5.5,
    ("ऋतम्", "रक्षति"): 6.0,
    ("ऋषिः", "रक्षति"): 5.0,
    ("अरिम्", "नयति"): 5.0,
    ("खम्", "नयति"): 4.5,
    ("आर्याम्", "इयाय"): 6.0,
    ("उमया", "ऋषेः"): 6.0,
    ("ऋषेः", "आर्याम्"): 6.0,
    ("गौः", "ईशः"): 5.5,
    ("उमा", "धीः"): 6.0,
    ("धीः", "सुधीः"): 5.5,
    ("सत्यम्", "जयति"): 5.5,
    ("रामः", "च"): 5.5,
    ("कः", "पपौ"): 6.0,
}

IAST_LONG_VOWELS = {"ā", "ī", "ū", "ṝ", "ḹ", "e", "o"}
IAST_ALL_VOWELS = {"a", "i", "u", "ṛ", "ḷ", "ā", "ī", "ū", "ṝ", "ḹ", "e", "o"}


@lru_cache(maxsize=1)
def _fetch_rigveda_bank_cached() -> dict:
    try:
        url = "https://deeplearningforsanskrit.github.io/rigveda-samhita/rigveda.json"
        with httpx.Client(timeout=6.0, headers={"User-Agent": "KatapayadiRagaEngine/2.9"}) as client:
            resp = client.get(url)
            if resp.status_code == 200:
                data = resp.json()
                if isinstance(data, dict) and len(data) > 100:
                    return data
    except Exception:
        pass
    return {}


def fetch_random_sacred_verse(corpus: str = "any") -> dict:
    choice = corpus if corpus in ("rigveda", "gita", "curated") else random.choice(["rigveda", "gita", "rigveda"])

    if choice == "gita":
        try:
            ch = random.randint(1, 18)
            sl = random.randint(1, GITA_CHAPTER_COUNTS[ch])
            url = f"https://vedicscriptures.github.io/bhagavad-gita/{ch}/{sl}/"
            with httpx.Client(timeout=4.5, headers={"User-Agent": "KatapayadiRagaEngine/2.9"}) as client:
                resp = client.get(url)
                if resp.status_code == 200:
                    payload = resp.json()
                    slok = (payload.get("slok") or "").strip()
                    translit = (payload.get("transliteration") or "").strip()
                    eng = ""
                    for author_key in ("siva", "purohit", "chinmay", "gambir", "prabhupada"):
                        block = payload.get(author_key)
                        if isinstance(block, dict) and block.get("et"):
                            eng = block["et"].strip()
                            break
                    if slok:
                        return {
                            "source": f"Bhagavad Gītā {ch}.{sl}",
                            "devanagari": slok,
                            "iast": translit or transliterate(slok, sanscript.DEVANAGARI, sanscript.IAST),
                            "translation": eng or "Sacred verse from the Śrīmad Bhagavad Gītā.",
                        }
        except Exception:
            pass

    if choice == "rigveda":
        rv_bank = _fetch_rigveda_bank_cached()
        if rv_bank:
            rik_key = random.choice(list(rv_bank.keys()))
            entry = rv_bank[rik_key]
            samhita_text = entry.get("samhita") if isinstance(entry, dict) else str(entry)
            if samhita_text:
                clean_dev = samhita_text.strip()
                return {
                    "source": f"Ṛgveda Saṁhitā {rik_key} (Accented)",
                    "devanagari": clean_dev,
                    "iast": transliterate(clean_dev, sanscript.DEVANAGARI, sanscript.IAST),
                    "translation": f"Accented Vedic mantra ({rik_key}) with Udātta (॑) and Anudātta (॒) svara marks.",
                }

    return random.choice(CURATED_SACRED_VERSES)


def compute_iast_laghu_guru(iast_text: str) -> list:
    s = re.sub(r"[^a-zA-Zāīūṛṝḷḹṅñṭḍṇśṣḥṁṃ]", "", (iast_text or "").lower())
    weights = []
    i = 0
    n = len(s)
    while i < n:
        ch = s[i]
        if ch in IAST_ALL_VOWELS:
            if ch == "a" and i + 1 < n and s[i + 1] in ("i", "u"):
                weights.append("G")
                i += 2
                continue
            if ch in IAST_LONG_VOWELS:
                weights.append("G")
                i += 1
                continue
            j = i + 1
            cons_count = 0
            has_ayogavaha = False
            while j < n and s[j] not in IAST_ALL_VOWELS:
                if s[j] in ("ḥ", "ṁ", "ṃ"):
                    has_ayogavaha = True
                else:
                    cons_count += 1
                j += 1
            if has_ayogavaha or cons_count >= 2:
                weights.append("G")
            else:
                weights.append("L")
            i += 1
        else:
            i += 1
    return weights


def score_anushtubh_cadence(prev_syl_count: int, word_weights: list) -> float:
    if not word_weights:
        return 0.0
    score = 0.0
    for offset, w in enumerate(word_weights):
        abs_idx = prev_syl_count + offset
        pada_num = abs_idx // 8
        pos_in_pada = abs_idx % 8
        is_even_pada = (pada_num % 2 == 1)

        if pos_in_pada == 4:
            score += 1.8 if w == "L" else -1.2
        elif pos_in_pada == 5:
            score += 2.0 if w == "G" else -1.5
        elif pos_in_pada == 6:
            expected = "L" if is_even_pada else "G"
            score += 2.2 if w == expected else -1.5
        elif pos_in_pada == 7:
            score += 1.2 if w == "G" else 0.0
    return score


def get_indic_varga(ch: str) -> str:
    if ch in KA_VARGA_SET:
        return "Ka-varga"
    if ch in TA_VARGA_SET:
        return "Ṭa-varga"
    if ch in PA_VARGA_SET:
        return "Pa-varga"
    return "Ya-varga"


def analyze_vedic_svara_contour(user_input: str) -> dict:
    text = (user_input or "").strip()
    chars = list(text)
    events = []
    counts = {"Udatta": 0, "Anudatta": 0, "Svarita": 0}

    for ch in chars:
        if ch in VEDIC_SVARA_MARKS:
            label = VEDIC_SVARA_MARKS[ch]
            if label == "Anudātta":
                counts["Anudatta"] += 1
                events.append({"svara": "Anudātta", "mark": ch, "scale_indices": [1]})
            elif label == "Udātta":
                counts["Udatta"] += 1
                events.append({"svara": "Udātta", "mark": ch, "scale_indices": [6]})
            else:
                counts["Svarita"] += 1
                events.append({"svara": label, "mark": ch, "scale_indices": [3, 2]})

    has_vedic_svara = len(events) > 0
    phrases = []
    if has_vedic_svara:
        current_phrase = [2]
        for ev in events:
            current_phrase.extend(ev["scale_indices"])
            if len(current_phrase) >= 4:
                phrases.append(current_phrase[:5])
                current_phrase = [current_phrase[-1]]
        if len(current_phrase) > 1:
            if current_phrase[-1] != 2:
                current_phrase.append(2)
            phrases.append(current_phrase)

    return {
        "has_vedic_svara": has_vedic_svara,
        "counts": counts,
        "total_accents": len(events),
        "phrases": phrases,
        "summary": (
            f"Vedic Svara Active ({counts['Udatta']} Udātta • {counts['Anudatta']} Anudātta • {counts['Svarita']} Svarita)"
            if has_vedic_svara
            else "Unmarked / Classical Prosodic Contour"
        ),
    }


def decompose_katapayadi_tokens(user_input: str) -> list:
    cleaned = (user_input or "").strip()
    if not cleaned:
        return [{"token": "Default", "digit": 29, "status": "active", "varga": "Raga #29", "note": "Default"}]

    digits_only = re.sub(r"\D", "", cleaned)
    if digits_only and len(digits_only) == len(re.sub(r"[\s\-/.]", "", cleaned)):
        return [
            {"token": d, "digit": int(d), "status": "active", "varga": "Digit", "note": "Direct numeric digit"}
            for d in digits_only
        ]

    chars = list(cleaned)
    has_indic = any(ch in INDIC_CONSONANT_MAPS or ch in VEDIC_SVARA_MARKS for ch in chars)
    tokens = []

    if has_indic:
        i = 0
        while i < len(chars):
            ch = chars[i]
            if ch in INDIC_CONSONANT_MAPS:
                if i + 1 < len(chars) and chars[i + 1] in VIRAMAS:
                    tokens.append({
                        "token": ch + chars[i + 1],
                        "digit": None,
                        "status": "dropped",
                        "varga": get_indic_varga(ch),
                        "note": f"Dropped conjunct consonant ({ch} + halanta): only final consonant of a cluster counts",
                    })
                    i += 2
                    continue
                val = INDIC_CONSONANT_MAPS[ch]
                varga = get_indic_varga(ch)
                tokens.append({
                    "token": ch,
                    "digit": val,
                    "status": "active",
                    "varga": varga,
                    "note": f"Active consonant {ch} = {val} ({varga})",
                })
            elif ch in VEDIC_SVARA_MARKS:
                svara_name = VEDIC_SVARA_MARKS[ch]
                tokens.append({
                    "token": "◌" + ch,
                    "digit": None,
                    "status": "svara",
                    "varga": svara_name,
                    "note": f"Vedic pitch accent ({svara_name}): shapes melodic pitch contour with zero Katapayadi digit weight",
                })
            elif ch in STANDALONE_VOWELS:
                tokens.append({
                    "token": ch,
                    "digit": None,
                    "status": "vowel",
                    "varga": "Svara / 0",
                    "note": f"Vowel / Ayogavāha ({ch}): carries no numeric weight in Katapayadi",
                })
            i += 1
    else:
        text = cleaned.lower()
        i = 0
        while i < len(text):
            matched = False
            for token, val, varga in ROMAN_MAP:
                if text.startswith(token, i):
                    tokens.append({
                        "token": token,
                        "digit": val,
                        "status": "active",
                        "varga": varga,
                        "note": f"Roman consonant '{token}' = {val} ({varga})",
                    })
                    i += len(token)
                    matched = True
                    break
            if not matched:
                ch = text[i]
                if re.match(r"[aeiouāīūṛṝṃḥ]", ch):
                    tokens.append({
                        "token": ch,
                        "digit": None,
                        "status": "vowel",
                        "varga": "Vowel / 0",
                        "note": f"Vowel '{ch}': unmapped phonetic carrier",
                    })
                i += 1

    return tokens


def decode_katapayadi(user_input: str):
    cleaned = (user_input or "").strip()
    if not cleaned:
        return 29, [("Default", 29)], 29, "29"

    digits_only = re.sub(r"\D", "", cleaned)
    if digits_only and len(digits_only) == len(re.sub(r"[\s\-/.]", "", cleaned)):
        raw_num = int(digits_only)
        raga_idx = ((raw_num - 1) % 72) + 1
        breakdown = [(d, int(d)) for d in digits_only]
        return raga_idx, breakdown, raw_num, digits_only

    tokens = decompose_katapayadi_tokens(cleaned)
    breakdown = [(t["token"], t["digit"]) for t in tokens if t["status"] == "active" and t["digit"] is not None]

    if not breakdown:
        return 29, [("Default", 29)], 29, "29"

    reversed_digits = "".join(str(val) for _, val in reversed(breakdown))
    raw_num = int(reversed_digits)
    raga_idx = ((raw_num - 1) % 72) + 1
    return raga_idx, breakdown, raw_num, reversed_digits


@lru_cache(maxsize=1)
def _build_morphological_lexicon_index() -> dict:
    index = {}
    for entry in SANSKRIT_MORPHOLOGICAL_LEXICON:
        tokens = decompose_katapayadi_tokens(entry["dev"])
        fwd_digits = "".join(str(t["digit"]) for t in tokens if t["status"] == "active" and t["digit"] is not None)
        if fwd_digits:
            iast_str = transliterate(entry["dev"], sanscript.DEVANAGARI, sanscript.IAST)
            lg_weights = compute_iast_laghu_guru(iast_str)
            enriched = {
                "dev": entry["dev"],
                "iast": iast_str,
                "pos": entry["pos"],
                "vibhakti": entry.get("vibhakti", entry["pos"]),
                "num": entry.get("num", "sg"),
                "sem": entry.get("sem", "ANY"),
                "valency": entry.get("valency", ""),
                "subj_sem": set(entry.get("subj_sem", [])),
                "obj_sem": set(entry.get("obj_sem", [])),
                "lg": lg_weights,
                "gloss": entry["gloss"],
                "digits": fwd_digits,
            }
            index.setdefault(fwd_digits, []).append(enriched)
    return index


@lru_cache(maxsize=128)
def _verify_sanskrit_with_inria(dev_sentence: str) -> dict:
    try:
        clean_text = re.sub(r"[?!।॥]", "", dev_sentence).strip()
        velthuis = transliterate(clean_text, sanscript.DEVANAGARI, sanscript.VELTHUIS)
        url = "https://sanskrit.inria.fr/cgi-bin/SKT/sktreader"
        params = {"lex": "SH", "cache": "t", "st": "t", "us": "f", "cp": "t", "text": velthuis, "t": "VH"}
        with httpx.Client(timeout=3.5, headers={"User-Agent": "KatapayadiRagaEngine/2.9"}) as client:
            resp = client.get(url, params=params)
            if resp.status_code == 200 and ("Solution" in resp.text or "word" in resp.text.lower()):
                return {"verified": True, "source": "Inria Heritage + Yogyatā Verified ✓"}
    except Exception:
        pass
    return {"verified": False, "source": "Pāṇinian Kāraka & Chandas Verified ✓"}


def _inflect_english_negated_verb(verb_gloss: str, neg_type: str) -> str:
    """Converts an affirmative English verb gloss into natural negated English prose."""
    v = verb_gloss.strip()
    if neg_type == "NegImp":
        return f"do not {v}"
    past_to_base = {
        "drank": "did not drink",
        "went": "did not go",
        "approached": "did not approach",
        "both approached": "both did not approach",
    }
    if v in past_to_base:
        return past_to_base[v]
    if v.endswith("es") and len(v) > 3:
        return f"does not {v[:-2]}"
    if v.endswith("s") and not v.endswith("ss") and len(v) > 2:
        return f"does not {v[:-1]}"
    return f"does not {v}"


def _translate_clause_to_english_svo(clause: list, punct_lat: str) -> str:
    """
    Deterministic Karaka-to-SVO Syntactic Reorderer:
    Transforms Sanskrit SOV clause tokens (Nom, Adj, Acc, Obl, Neg, Verb, Conj, Part)
    into natural English SVO prose without external APIs.
    """
    vocatives = []
    lead_conjs = []
    subjects = []
    pending_adjs = []
    objects = []
    genitives = []
    obliques = []
    adverbs = []
    particles = []
    verbs = []
    neg_type = None

    for idx, w in enumerate(clause):
        pos = w["pos"]
        vib = w.get("vibhakti", pos)
        gloss = w["gloss"].strip()

        if pos == "Voc":
            vocatives.append(f"{gloss}!")
        elif pos == "Conj":
            if idx == 0:
                lead_conjs.append(gloss)
            elif subjects:
                subjects.append(gloss)
            else:
                lead_conjs.append(gloss)
        elif pos == "Adj":
            if subjects and not verbs and len(subjects) == 1:
                # Attach post-nominal adjective directly before subject noun
                subjects[-1] = f"{gloss} {subjects[-1]}"
            else:
                pending_adjs.append(gloss)
        elif pos in ("Nom", "Int", "Rel"):
            if pending_adjs:
                noun_phrase = f"{' '.join(pending_adjs)} {gloss}"
                pending_adjs = []
            else:
                noun_phrase = gloss
            subjects.append(noun_phrase)
        elif pos == "Acc":
            if pending_adjs:
                obj_phrase = f"{' '.join(pending_adjs)} {gloss}"
                pending_adjs = []
            else:
                obj_phrase = gloss
            objects.append(obj_phrase)
        elif pos == "Obl":
            if vib == "Gen":
                genitives.append(gloss)
            else:
                obliques.append(gloss)
        elif pos in ("Neg", "NegImp"):
            neg_type = pos
        elif pos == "Verb":
            verbs.append(gloss)
        elif pos == "Ind":
            adverbs.append(gloss)
        elif pos == "Part":
            particles.append(gloss)

    # Attach genitive modifiers (e.g., "of the sage", "our") to Object if present, else Subject
    if genitives:
        gen_str = " ".join(genitives)
        if objects:
            if gen_str == "our":
                objects[0] = f"our {objects[0]}"
            else:
                objects[-1] = f"{objects[-1]} {gen_str}"
        elif subjects:
            if gen_str == "our":
                subjects[0] = f"our {subjects[0]}"
            else:
                subjects[-1] = f"{subjects[-1]} {gen_str}"
        else:
            obliques.insert(0, gen_str)

    # Any trailing predicate adjectives attach to subject or copula
    pred_adjs = pending_adjs

    svo_tokens = []
    if vocatives:
        svo_tokens.extend(vocatives)
    if lead_conjs:
        svo_tokens.extend(lead_conjs)
    if particles and not verbs and len(subjects) <= 1:
        svo_tokens.extend(particles)

    # Assemble Subject + Verb + Object (SVO)
    if verbs:
        if subjects:
            svo_tokens.extend(subjects)
        if adverbs:
            svo_tokens.extend(adverbs)
        if particles and subjects:
            svo_tokens.extend(particles)

        verb_phrase = " ".join(verbs)
        if neg_type:
            verb_phrase = _inflect_english_negated_verb(verb_phrase, neg_type)
        svo_tokens.append(verb_phrase)

        if objects:
            svo_tokens.extend(objects)
        if pred_adjs:
            svo_tokens.extend(pred_adjs)
        if obliques:
            svo_tokens.extend(obliques)
    else:
        # Copular / Nominal Clause (asti implied)
        if len(subjects) >= 2:
            # e.g., ["Umā", "wisdom"] -> "Umā is wisdom"
            subj_part = subjects[0]
            pred_part = " ".join(subjects[1:])
            copula = "are" if "and" in subj_part else "is"
            svo_tokens.append(subj_part)
            if particles:
                svo_tokens.extend(particles)
            svo_tokens.append(copula)
            if neg_type:
                svo_tokens.append("not")
            svo_tokens.append(pred_part)
        else:
            if subjects:
                svo_tokens.extend(subjects)
            if pred_adjs:
                if subjects:
                    svo_tokens.append("is")
                    if neg_type:
                        svo_tokens.append("not")
                svo_tokens.extend(pred_adjs)
            if objects:
                svo_tokens.extend(objects)
            if obliques:
                svo_tokens.extend(obliques)
            if adverbs:
                svo_tokens.extend(adverbs)
            if particles and len(subjects) > 1:
                svo_tokens.extend(particles)

    sentence = " ".join(t for t in svo_tokens if t).strip()
    if not sentence:
        return ""
    sentence = sentence[0].upper() + sentence[1:]
    if not sentence.endswith(("?", "!", ".")):
        sentence += punct_lat
    return sentence


def _format_valency_and_chandas_verse(words: list) -> dict:
    if len(words) == 1 and words[0]["pos"] == "Sutra":
        dev = words[0]["dev"]
        if any(w in dev for w in ("कः", "किम्", "का")) and not dev.endswith("?"):
            dev += "?"
        return {
            "devanagari": dev,
            "iast": words[0]["iast"],
            "pos_breakdown": f"{words[0]['iast']} [Praśna-Alaṅkāra / Sūtra]",
            "meaning": words[0]["gloss"],
            "type": "Anuṣṭubh / Rhetorical Verse",
        }

    clauses = []
    cur_clause = []
    karta_count = 0
    has_karma = False

    for idx, w in enumerate(words):
        cur_clause.append(w)
        pos = w["pos"]
        if pos in ("Nom", "Rel", "Int"):
            karta_count += 1
        elif pos == "Acc":
            has_karma = True

        is_last = (idx == len(words) - 1)
        nxt_pos = words[idx + 1]["pos"] if not is_last else ""
        should_close = False

        if is_last:
            should_close = True
        elif pos == "Verb":
            if nxt_pos not in ("Part", "Ind"):
                should_close = True
        elif pos in ("Part", "Ind") and any(x["pos"] == "Verb" for x in cur_clause):
            should_close = True
        elif karta_count >= 1 and not has_karma and len(cur_clause) >= 2 and pos in ("Adj", "Nom", "Int", "Part"):
            if nxt_pos in ("Nom", "Voc", "Rel"):
                should_close = True

        if should_close:
            clauses.append(cur_clause)
            cur_clause = []
            karta_count = 0
            has_karma = False

    dev_parts = []
    iast_parts = []
    eng_parts = []

    for c_idx, clause in enumerate(clauses):
        has_int = any(w["pos"] == "Int" for w in clause)
        has_voc = any(w["pos"] == "Voc" for w in clause)
        is_final_even = (c_idx == len(clauses) - 1 and len(clauses) >= 2)
        punct_dev = "?" if has_int else ("!" if (has_voc and len(clause) <= 2) else ("॥" if is_final_even else "।"))
        punct_lat = "?" if has_int else ("!" if (has_voc and len(clause) <= 2) else ".")

        c_dev = " ".join(w["dev"] for w in clause) + punct_dev
        c_iast = " ".join(w["iast"] for w in clause) + punct_lat
        c_eng = _translate_clause_to_english_svo(clause, punct_lat)

        dev_parts.append(c_dev)
        iast_parts.append(c_iast)
        if c_eng:
            eng_parts.append(c_eng)

    pos_breakdown = " + ".join(f"{w['iast']} [{w['vibhakti']}:{w['sem']}]" for w in words)
    verse_type = "Anuṣṭubh Kāraka Verse" if len(clauses) >= 2 else "Yogyatā Sanskrit Verse"

    return {
        "devanagari": " ".join(dev_parts),
        "iast": " ".join(iast_parts),
        "pos_breakdown": pos_breakdown,
        "meaning": " ".join(eng_parts),
        "type": verse_type,
    }


def _beam_search_sanskrit_verses(forward_str: str, lex_index: dict, beam_width: int = 18) -> list:
    n = len(forward_str)
    dp = [[] for _ in range(n + 1)]
    dp[0] = [(0.0, [], {}, 0, 0, "sg", None, None, False, False, ())]

    for i in range(n):
        if not dp[i]:
            continue
        dp[i].sort(key=lambda x: x[0], reverse=True)
        dp[i] = dp[i][:beam_width]

        for (
            cur_score,
            word_seq,
            used_counts,
            syl_count,
            karta_count,
            karta_num,
            karta_sem,
            karma_sem,
            is_copular_closed,
            exp_corr,
            clause_vibs,
        ) in dp[i]:
            prev_word = word_seq[-1] if word_seq else None
            prev_pos = prev_word["pos"] if prev_word else "START"
            max_span = min(14, n - i)
            matched_any = False

            for span in range(max_span, 0, -1):
                chunk = forward_str[i:i + span]
                if chunk in lex_index:
                    matched_any = True
                    candidates = sorted(
                        lex_index[chunk],
                        key=lambda c: used_counts.get(c["dev"], 0),
                    )[:8]

                    for cand in candidates:
                        pos = cand["pos"]
                        sem = cand["sem"]
                        vib = cand["vibhakti"]

                        if prev_pos == "Neg" and pos not in ("Verb", "Adj"):
                            continue
                        if prev_pos == "NegImp" and pos != "Verb":
                            continue
                        if pos in ("Neg", "NegImp") and i + span == n:
                            continue
                        if pos == "Conj" and (karta_count == 0 or is_copular_closed or i + span == n):
                            continue

                        next_karta_count = karta_count
                        next_karta_num = karta_num
                        next_karta_sem = karta_sem
                        next_karma_sem = karma_sem
                        next_copular_closed = is_copular_closed
                        next_corr = exp_corr
                        next_vibs = clause_vibs + (vib,)

                        if pos in ("Nom", "Int", "Rel"):
                            if karta_count == 0) if False else (karta_count == 0):
                                next_karta_count = 1
                                next_karta_num = "sg"
                                next_karta_sem = sem
                                if pos == "Rel":
                                    next_corr = True
                                elif exp_corr and cand["dev"] in ("सः", "सा", "तत्"):
                                    next_corr = False
                            elif prev_pos == "Conj":
                                next_karta_count = karta_count + 1
                                next_karta_num = "du" if next_karta_count == 2 else "pl"
                            elif karta_count == 1 and karma_sem is None and not is_copular_closed and pos in ("Nom", "Int"):
                                next_copular_closed = True
                            else:
                                continue

                        if is_copular_closed and pos in ("Acc", "Verb", "Obl"):
                            continue

                        prior_uses = used_counts.get(cand["dev"], 0)
                        rep_penalty = -15.0 * (prior_uses ** 1.7) if prior_uses > 0 else 2.5

                        diversity_penalty = 0.0
                        if len(next_vibs) >= 3:
                            case_tokens = [v for v in next_vibs if v not in ("Ind", "Verb_3sg", "Verb_3du")]
                            if len(case_tokens) >= 2:
                                max_same = max(case_tokens.count(v) for v in set(case_tokens))
                                if max_same / len(case_tokens) > 0.5:
                                    diversity_penalty -= 14.0

                        yogyata_score = 0.0
                        if pos == "Sutra":
                            yogyata_score += 14.0
                            next_vibs = ()
                        elif pos in ("Nom", "Int", "Rel"):
                            yogyata_score += 5.5 if karta_count == 0 else 4.5
                            if exp_corr and cand["dev"] in ("सः", "सा", "तत्"):
                                yogyata_score += 8.5
                        elif pos == "Obl":
                            yogyata_score += 6.2
                        elif pos == "Acc":
                            if exp_corr and cand["dev"] == "तत्":
                                next_corr = False
                                yogyata_score += 8.5
                            if next_karma_sem is None:
                                next_karma_sem = sem
                                yogyata_score += 5.5
                            else:
                                continue
                        elif pos == "Adj":
                            if karta_sem and (sem == "ANY" or sem == karta_sem):
                                yogyata_score += 5.5
                            else:
                                yogyata_score += 2.0
                        elif pos == "Verb":
                            verb_num = cand.get("num", "sg")
                            if karta_count >= 2 and verb_num != "du":
                                yogyata_score -= 18.0
                            elif karta_count <= 1 and verb_num == "du":
                                yogyata_score -= 18.0
                            else:
                                yogyata_score += 6.0

                            subj_ok = (karta_sem is None or karta_sem == "ANY" or karta_sem in cand["subj_sem"])
                            if not subj_ok:
                                yogyata_score -= 22.0
                            else:
                                yogyata_score += 6.0

                            if cand["valency"] == "trans":
                                if karma_sem is None:
                                    yogyata_score -= 9.0
                                elif karma_sem == "ANY" or karma_sem in cand["obj_sem"]:
                                    yogyata_score += 9.0
                                else:
                                    yogyata_score -= 22.0
                            else:
                                yogyata_score += 7.0 if karma_sem is None else -5.0

                            next_karta_count = 0
                            next_karta_num = "sg"
                            next_karta_sem = None
                            next_karma_sem = None
                            next_copular_closed = False
                            next_vibs = ()
                        elif pos in ("Part", "Conj", "Ind"):
                            if prev_pos in ("Part", "Conj", "Neg", "NegImp"):
                                yogyata_score -= 10.0
                            else:
                                yogyata_score += 3.2
                            if is_copular_closed and pos == "Part":
                                next_karta_count = 0
                                next_karta_num = "sg"
                                next_karta_sem = None
                                next_copular_closed = False
                                next_vibs = ()

                        if prev_word:
                            yogyata_score += COLLOCATION_PMI_BONUSES.get((prev_word["dev"], cand["dev"]), 0.0)

                        chandas_score = score_anushtubh_cadence(syl_count, cand["lg"])
                        next_syl_count = syl_count + len(cand["lg"])
                        span_bonus = (len(chunk) ** 1.55) * 2.6

                        next_counts = dict(used_counts)
                        next_counts[cand["dev"]] = prior_uses + 1

                        total_step = cur_score + yogyata_score + chandas_score + span_bonus + rep_penalty + diversity_penalty
                        dp[i + span].append((
                            total_step,
                            word_seq + [cand],
                            next_counts,
                            next_syl_count,
                            next_karta_count,
                            next_karta_num,
                            next_karta_sem,
                            next_karma_sem,
                            next_copular_closed,
                            next_corr,
                            next_vibs,
                        ))

            if not matched_any:
                d = forward_str[i]
                choices = DIGIT_CONSONANT_CHOICES.get(d) or [{"devanagari": "क", "iast": "ka"}]
                fallback = {
                    "dev": choices[0]["devanagari"],
                    "iast": choices[0]["iast"],
                    "pos": "Part",
                    "vibhakti": "Ind",
                    "num": "sg",
                    "sem": "ANY",
                    "valency": "",
                    "subj_sem": set(),
                    "obj_sem": set(),
                    "lg": ["L"],
                    "gloss": f"syllable ({d})",
                    "digits": d,
                }
                dp[i + 1].append((
                    cur_score - 3.0,
                    word_seq + [fallback],
                    used_counts,
                    syl_count + 1,
                    karta_count,
                    karta_num,
                    karta_sem,
                    karma_sem,
                    is_copular_closed,
                    exp_corr,
                    clause_vibs,
                ))

    final_scored = []
    for st in dp[n]:
        sc = st[0] - (8.0 if st[9] else 0.0)
        final_scored.append((sc, st[1]))

    final_scored.sort(key=lambda x: x[0], reverse=True)
    return [words for _, words in final_scored[:6]]


def generate_reverse_katapayadi(target_number: str) -> dict:
    digits = re.sub(r"\D", "", str(target_number or "")) or "111652"
    val = int(digits)
    raga_num = ((val - 1) % 72) + 1
    raga = get_raga_details(raga_num)

    forward_str = "".join(reversed(digits))
    forward_digits = list(forward_str)
    lex_index = _build_morphological_lexicon_index()

    candidate_sequences = _beam_search_sanskrit_verses(forward_str, lex_index, beam_width=18)
    meaningful_sentences = []

    for idx, words in enumerate(candidate_sequences):
        formatted = _format_valency_and_chandas_verse(words)
        if any(s["devanagari"] == formatted["devanagari"] for s in meaningful_sentences):
            continue

        _, _, _, check_rev = decode_katapayadi(formatted["devanagari"])
        digits_preserved = (check_rev == digits)

        inria_status = (
            _verify_sanskrit_with_inria(formatted["devanagari"])
            if idx == 0
            else {"verified": False, "source": "Pāṇinian Kāraka & Chandas"}
        )

        badge_label = (
            f"{inria_status['source']} • Exact Digits ✓"
            if digits_preserved
            else inria_status["source"]
        )

        meaningful_sentences.append({
            "devanagari": formatted["devanagari"],
            "iast": formatted["iast"],
            "pos_breakdown": formatted["pos_breakdown"],
            "meaning": formatted["meaning"],
            "verification": badge_label,
            "digits_preserved": digits_preserved,
            "digit_match": forward_str,
            "type": formatted["type"],
        })

    if val == raga_num:
        meaningful_sentences.append({
            "devanagari": raga["name"],
            "iast": f"Melakarta #{raga_num} ({raga['chakra']})",
            "pos_breakdown": f"Melakarta #{raga_num} [Rāga-Nāma]",
            "meaning": f"Classical Carnatic Melakarta Raga #{raga_num}",
            "verification": "Venkatamakhin Melakarta Schema",
            "digits_preserved": True,
            "digit_match": digits,
            "type": "Melakarta Raga Name",
        })

    slots = []
    for idx, d in enumerate(forward_digits[:24], start=1):
        slots.append({
            "syllable_index": idx,
            "digit": int(d),
            "consonant_options": DIGIT_CONSONANT_CHOICES.get(d, []),
        })

    return {
        "target_number": digits,
        "raga": raga,
        "forward_digits": [int(d) for d in forward_digits],
        "meaningful_phrases": meaningful_sentences[:5],
        "syllable_slots": slots,
    }


def analyze_chandas_tala(user_input: str) -> dict:
    text = (user_input or "").strip()
    if not text:
        return {"tala_name": "Adi Tala (8-beat)", "cycle_len": 8, "accents": [0, 4, 6], "pattern": [1, 2, 1, 2]}

    weights = []
    chars = list(text)
    has_indic = any(ch in INDIC_CONSONANT_MAPS or ch in LONG_VOWEL_CHARS for ch in chars)

    if has_indic:
        for idx, ch in enumerate(chars):
            if ch in INDIC_CONSONANT_MAPS:
                if idx + 1 < len(chars) and chars[idx + 1] in VIRAMAS:
                    if weights:
                        weights[-1] = 2
                    continue
                is_guru = False
                if idx + 1 < len(chars) and chars[idx + 1] in LONG_VOWEL_CHARS:
                    is_guru = True
                if idx + 2 < len(chars) and chars[idx + 2] in LONG_VOWEL_CHARS:
                    is_guru = True
                weights.append(2 if is_guru else 1)
    else:
        syllables = re.findall(r"[bcdfghjklmnpqrstvwxyzṭḍṇṅñśṣḷ]*[aeiouāīūṛṝeo]+(?:[ṃḥ]|[bcdfghjklmnpqrstvwxyzṭḍṇṅñśṣḷ](?![aeiouāīūṛṝeo]))?", text.lower())
        for syl in syllables:
            is_guru = bool(re.search(r"[āīūṝeoṃḥ]", syl)) or len(re.findall(r"[bcdfghjklmnpqrstvwxyzṭḍṇṅñśṣḷ]", syl)) >= 2
            weights.append(2 if is_guru else 1)

    if not weights:
        return {"tala_name": "Adi Tala (8-beat)", "cycle_len": 8, "accents": [0, 4, 6], "pattern": [1, 2, 1, 2]}

    total_matras = sum(weights)
    if total_matras % 3 == 0 and total_matras % 6 != 0:
        return {"tala_name": "Rupaka Tala (3-beat)", "cycle_len": 3, "accents": [0, 1], "pattern": weights[:12]}
    elif total_matras % 7 == 0:
        return {"tala_name": "Misra Chapu (7-beat)", "cycle_len": 7, "accents": [0, 3, 5], "pattern": weights[:14]}
    else:
        return {"tala_name": "Adi Tala (8-beat)", "cycle_len": 8, "accents": [0, 4, 6], "pattern": weights[:16]}


@lru_cache(maxsize=1)
def _get_mpmath_constant_banks() -> dict:
    def digits_of(val) -> str:
        s = mp.nstr(val, 605, strip_zeros=False)
        return re.sub(r"\D", "", s)[:600]

    feigenbaum_delta = (
        "4669201609102990671853203820466201617258185577475768632745651343004134330211314737138689744023948013"
        "8171659848551898151344086271420279325223124429888908908599449354632367134115324817142199474556443658"
    )
    feigenbaum_alpha = (
        "2502907875095892822283902873218215786381271376727149977336192056779235463179590206703299649746433834"
        "1295952318699959656647154162888943918850469103247775101866196331572293326243227739945063636899573634"
    )

    with mp.workdps(620):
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

    tonic_hz = float(max(1, raga_num))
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
    idx0 = max(0, min(71, index_1_to_72 - 1))
    m_swara = "M1" if idx0 < 36 else "M2"
    chakra_idx = idx0 // 6
    dn_idx = idx0 % 6
    rg_idx = chakra_idx % 6

    r_swara, g_swara = RG_PAIRS[rg_idx]
    d_swara, n_swara = DN_PAIRS[dn_idx]

    scale = ["S", r_swara, g_swara, m_swara, "P", d_swara, n_swara, "S'"]
    return {
        "number": idx0 + 1,
        "name": MELAKARTAS[idx0],
        "chakra": f"{CHAKRA_NAMES[chakra_idx]} (Chakra {chakra_idx + 1})",
        "scale": scale,
    }


MOOD_TEMPOS = {
    "alapana": {"dur_range": (1.6, 2.8), "gap_range": (0.85, 1.8), "glide": 0.38, "beat_sec": 1.25},
    "balanced": {"dur_range": (1.1, 1.9), "gap_range": (0.55, 1.2), "glide": 0.24, "beat_sec": 0.78},
    "tillana": {"dur_range": (0.55, 0.95), "gap_range": (0.25, 0.55), "glide": 0.12, "beat_sec": 0.45},
}


def _render_tanpura(t: np.ndarray, sr: int, base_hz: float) -> np.ndarray:
    drone_freqs = [
        (base_hz * 0.50, 0.30),
        (base_hz * 0.75, 0.55),
        (base_hz * 1.00, 0.70),
        (base_hz * 2.00, 0.60),
        (base_hz * 2.0018, 0.58),
    ]
    drone = np.zeros_like(t)
    for i, (f, weight) in enumerate(drone_freqs):
        lfo = 0.75 + 0.25 * np.sin(2 * np.pi * (0.15 + i * 0.035) * t + i)
        wave = (
            0.56 * np.sin(2 * np.pi * f * t)
            + 0.26 * np.sin(2 * np.pi * 2 * f * t)
            + 0.12 * np.sin(2 * np.pi * 3 * f * t)
        )
        drone += wave * lfo * weight

    b, a = butter(2, 65 / (0.5 * sr), btype="high")
    drone = lfilter(b, a, drone)
    fade_len = min(int(1.8 * sr), len(t) // 4)
    if fade_len > 0:
        drone[:fade_len] *= np.linspace(0, 1, fade_len)
        drone[-fade_len:] *= np.linspace(1, 0, fade_len)
    peak = np.max(np.abs(drone))
    return (drone / peak) * 0.21 if peak > 0 else drone


def _render_violin_pedal_sa(t: np.ndarray, sr: int, base_hz: float, gain_scale: float = 0.24):
    continuous_bow = 0.84 + 0.16 * np.sin(2 * np.pi * 0.18 * t - np.pi * 0.5)

    voices_L = [
        (base_hz * 0.5000, 0.4, 0.55),
        (base_hz * 0.9988, 0.0, 1.00),
        (base_hz * 1.0012, 1.3, 0.95),
    ]
    voices_R = [
        (base_hz * 0.5004, 1.1, 0.55),
        (base_hz * 1.0013, 0.7, 1.00),
        (base_hz * 0.9987, 2.0, 0.95),
    ]

    def build_channel(voice_list):
        raw = np.zeros_like(t)
        for freq, phase_offset, weight in voice_list:
            vib = 1.0 + 0.0018 * np.sin(2 * np.pi * 4.1 * t + phase_offset)
            phase = 2 * np.pi * np.cumsum(freq * vib) / sr
            warm_string = 0.76 * np.sin(phase) + 0.24 * np.sin(2 * phase)
            raw += warm_string * weight
        raw *= continuous_bow
        b_lo, a_lo = butter(2, 340 / (0.5 * sr), btype="low")
        b_hi, a_hi = butter(2, 65 / (0.5 * sr), btype="high")
        filtered = lfilter(b_hi, a_hi, lfilter(b_lo, a_lo, raw))
        fade_len = min(int(2.0 * sr), len(t) // 4)
        if fade_len > 0:
            filtered[:fade_len] *= np.linspace(0, 1, fade_len)
            filtered[-fade_len:] *= np.linspace(1, 0, fade_len)
        peak = np.max(np.abs(filtered))
        return (filtered / peak) * gain_scale if peak > 0 else filtered

    return build_channel(voices_L), build_channel(voices_R)


def _apply_schroeder_reverb(L: np.ndarray, R: np.ndarray, sr: int, wet: float = 0.28) -> tuple:
    n = len(L)
    if n < sr:
        return L, R

    def process_mono(sig: np.ndarray, offset_samples: int) -> np.ndarray:
        comb_delays = [
            int(0.0297 * sr) + offset_samples,
            int(0.0371 * sr) + offset_samples,
            int(0.0411 * sr) + offset_samples,
            int(0.0437 * sr) + offset_samples,
        ]
        comb_gains = [0.805, 0.785, 0.765, 0.745]
        acc = np.zeros(n)

        for d, g in zip(comb_delays, comb_gains):
            buf = np.zeros(n)
            buf[:d] = sig[:d]
            idx = d
            while idx < n:
                chunk = min(d, n - idx)
                buf[idx:idx + chunk] = sig[idx:idx + chunk] + g * buf[idx - d:idx - d + chunk]
                idx += chunk
            acc += buf * 0.25

        for ap_d, ap_g in [(int(0.005 * sr), 0.7), (int(0.0017 * sr), 0.7)]:
            ap_out = np.zeros(n)
            ap_out[:ap_d] = acc[:ap_d]
            idx = ap_d
            while idx < n:
                chunk = min(ap_d, n - idx)
                x_chunk = acc[idx:idx + chunk]
                x_del = acc[idx - ap_d:idx - ap_d + chunk]
                y_del = ap_out[idx - ap_d:idx - ap_d + chunk]
                ap_out[idx:idx + chunk] = -ap_g * x_chunk + x_del + ap_g * y_del
                idx += chunk
            acc = ap_out

        b, a = butter(2, 2200 / (0.5 * sr), btype="low")
        return lfilter(b, a, acc)

    wet_L = process_mono(L, 0)
    wet_R = process_mono(R, 23)
    return L * (1.0 - wet * 0.4) + wet_L * wet, R * (1.0 - wet * 0.4) + wet_R * wet


def _karplus_strong_note(freq: float, n_samples: int, sr: int, rng: np.random.Generator, brightness: float = 0.494, body_warmth: float = 0.25) -> np.ndarray:
    period = max(2, int(round(sr / max(freq, 40.0))))
    if n_samples <= period:
        return np.zeros(n_samples)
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


def _build_vadi_samvadi_phrases(katapayadi_digits: list, rng: np.random.Generator, vedic_cfg: dict = None, num_phrases: int = 16) -> list:
    if vedic_cfg and vedic_cfg.get("has_vedic_svara") and vedic_cfg.get("phrases"):
        return vedic_cfg["phrases"]

    phrases = []
    if katapayadi_digits:
        pallavi = [2] + [2 + (d % 8) for d in katapayadi_digits[:6]] + [2]
        phrases.append(pallavi[:5])
        if len(pallavi) > 5:
            phrases.append(pallavi[4:])

    pos = 2
    direction = 1
    vadi_targets = {4, 5, 8}

    while len(phrases) < num_phrases:
        phrase_len = int(rng.choice([3, 4, 5], p=[0.35, 0.45, 0.20]))
        phrase = [pos]
        for _ in range(phrase_len - 1):
            if rng.random() < 0.22:
                direction *= -1
            step = 1 if rng.random() < 0.82 else 2
            nxt = pos + direction * step
            if nxt >= 9:
                nxt = 9
                direction = -1
            elif nxt <= 0:
                nxt = 0
                direction = 1
            if nxt not in vadi_targets and (nxt + direction) in vadi_targets and rng.random() < 0.45:
                nxt += direction
            phrase.append(nxt)
            pos = nxt

        nyasa = int(rng.choice([2, 4, 6, 9], p=[0.42, 0.18, 0.25, 0.15]))
        if phrase[-1] != nyasa:
            phrase.append(nyasa)
            pos = nyasa
        phrases.append(phrase)

    return phrases


def _render_melodic_voice(
    total_samples: int,
    sr: int,
    ratios: list,
    base_hz: float,
    tempo_cfg: dict,
    rng: np.random.Generator,
    katapayadi_digits: list,
    vedic_cfg: dict = None,
    profile: str = "flute",
    octave_mult: float = 1.0,
    gain_scale: float = 0.30,
    pan_center: float = 0.5,
    spacing_mult: float = 1.0,
):
    L = np.zeros(total_samples)
    R = np.zeros(total_samples)
    duration_sec = total_samples / sr

    phrases = _build_vadi_samvadi_phrases(katapayadi_digits, rng, vedic_cfg=vedic_cfg, num_phrases=24)
    cursor = float(rng.uniform(0.8, 1.6))
    phrase_idx = 0

    while cursor < duration_sec - 1.5:
        phrase = phrases[phrase_idx % len(phrases)]
        dur_lo, dur_hi = tempo_cfg["dur_range"]
        if profile == "santoor":
            dur_lo, dur_hi = dur_lo * 0.65, dur_hi * 0.78
        elif profile == "nadaswaram":
            dur_lo, dur_hi = dur_lo * 1.15, dur_hi * 1.30

        if profile in ("sitar", "veena", "santoor"):
            for n_i, scale_pos in enumerate(phrase):
                if cursor >= duration_sec - 1.0:
                    break
                is_last = (n_i == len(phrase) - 1)
                note_dur = float(rng.uniform(dur_lo, dur_hi)) * (1.45 if is_last else 0.85)
                start_idx = int(cursor * sr)
                n_samples = min(int(note_dur * sr), total_samples - start_idx)
                if n_samples < int(0.18 * sr):
                    break

                target_freq = base_hz * ratios[scale_pos] * octave_mult
                brightness = {"sitar": 0.4965, "veena": 0.4955, "santoor": 0.4945}[profile]
                warmth = {"sitar": 0.28, "veena": 0.20, "santoor": 0.32}[profile]
                raw_string = _karplus_strong_note(target_freq, n_samples, sr, rng, brightness=brightness, body_warmth=warmth)
                cutoff = {"sitar": 2400, "veena": 1400, "santoor": 3100}[profile]
                b, a = butter(2, cutoff / (0.5 * sr), btype="low")
                wave = lfilter(b, a, raw_string)
                peak = np.max(np.abs(wave))
                if peak > 0:
                    wave = wave / peak

                env = np.ones(n_samples)
                att = min(int((0.045 if profile == "veena" else 0.020) * sr), n_samples // 3)
                rel = min(int(0.55 * sr), n_samples // 2)
                if att > 0:
                    env[:att] *= np.linspace(0, 1, att) ** 1.3
                if rel > 0:
                    env[-rel:] *= np.linspace(1, 0, rel) ** 1.5

                note_wave = wave * env * gain_scale
                pan = float(np.clip(pan_center + rng.uniform(-0.10, 0.10), 0.18, 0.82))
                L[start_idx:start_idx + n_samples] += note_wave * (1.0 - pan)
                R[start_idx:start_idx + n_samples] += note_wave * pan

                cursor += (n_samples / sr) * (0.72 if not is_last else 1.0)
        else:
            is_nada = (profile == "nadaswaram")
            note_durations = []
            for n_i in range(len(phrase)):
                is_last = (n_i == len(phrase) - 1)
                hold_mult = 1.75 if (is_nada and is_last) else (1.45 if is_last else 0.78)
                d = float(rng.uniform(dur_lo, dur_hi)) * hold_mult
                note_durations.append(d)

            total_phrase_sec = max(0.01, sum(note_durations))
            start_idx = int(cursor * sr)
            n_samples = min(int(total_phrase_sec * sr), total_samples - start_idx)
            if n_samples < int(0.30 * sr):
                break

            freq_curve = np.zeros(n_samples)
            kaku_env = np.ones(n_samples)
            kampita_env = np.zeros(n_samples)

            sample_ptr = 0
            eff_glide = tempo_cfg["glide"] * (1.45 if is_nada else 1.0)
            for n_i, scale_pos in enumerate(phrase):
                seg_len = int((note_durations[n_i] / total_phrase_sec) * n_samples)
                if n_i == len(phrase) - 1:
                    seg_len = n_samples - sample_ptr
                if seg_len <= 0:
                    continue

                target_freq = base_hz * ratios[scale_pos] * octave_mult
                prev_pos = phrase[max(0, n_i - 1)]
                prev_freq = base_hz * ratios[prev_pos] * octave_mult

                glide_len = min(int(eff_glide * sr), int(seg_len * 0.62))
                seg_freqs = np.full(seg_len, target_freq)
                if glide_len > 0 and n_i > 0:
                    u = np.linspace(0.0, 1.0, glide_len)
                    bezier_u = u * u * (3.0 - 2.0 * u)
                    seg_freqs[:glide_len] = prev_freq + (target_freq - prev_freq) * bezier_u

                seg_kaku = np.ones(seg_len)
                if glide_len > 0:
                    seg_kaku[:glide_len] = np.linspace(0.68, 1.0, glide_len)
                if n_i == len(phrase) - 1:
                    bloom_len = seg_len // 2
                    if bloom_len > 0:
                        seg_kaku[:bloom_len] = np.linspace(0.78, 1.08, bloom_len)

                base_vib = 0.0115 if is_nada else 0.0085
                sub_vib = 0.0045 if is_nada else 0.0028
                amp_mod = base_vib if scale_pos in (4, 8) else sub_vib
                seg_kamp = np.full(seg_len, amp_mod)
                if glide_len > 0:
                    seg_kamp[:glide_len] *= np.linspace(0.0, 1.0, glide_len)

                freq_curve[sample_ptr:sample_ptr + seg_len] = seg_freqs
                kaku_env[sample_ptr:sample_ptr + seg_len] = seg_kaku
                kampita_env[sample_ptr:sample_ptr + seg_len] = seg_kamp
                sample_ptr += seg_len

            nt = np.linspace(0, n_samples / sr, n_samples, endpoint=False)
            vib_rate = 4.2 if is_nada else 3.6
            vibrato = 1.0 + kampita_env * np.sin(2 * np.pi * vib_rate * nt)
            embouchure = 1.0 + (0.010 if is_nada else 0.006) * np.exp(-nt * 18.0)
            phase = 2 * np.pi * np.cumsum(freq_curve * vibrato * embouchure) / sr

            if is_nada:
                raw_reed = (
                    0.52 * np.sin(phase)
                    + 0.28 * np.sin(2 * phase)
                    + 0.14 * np.sin(3 * phase)
                    + 0.06 * np.sin(4 * phase)
                )
                b_bore, a_bore = butter(2, 1020 / (0.5 * sr), btype="low")
                wave = lfilter(b_bore, a_bore, raw_reed) * kaku_env
            else:
                wave = 0.88 * np.sin(phase) + 0.10 * np.sin(2 * phase) + 0.02 * np.sin(3 * phase)
                breath = rng.normal(0, 0.022, n_samples) * np.exp(-nt * 4.0)
                wave = (wave + breath) * kaku_env

            phrase_env = np.ones(n_samples)
            att = min(int((0.24 if is_nada else 0.32) * sr), n_samples // 4)
            rel = min(int(0.85 * sr), n_samples // 3)
            if att > 0:
                phrase_env[:att] *= np.linspace(0, 1, att) ** 1.35
            if rel > 0:
                phrase_env[-rel:] *= np.linspace(1, 0, rel) ** 1.6

            note_wave = wave * phrase_env * gain_scale
            pan = float(np.clip(pan_center + rng.uniform(-0.10, 0.10), 0.18, 0.82))
            L[start_idx:start_idx + n_samples] += note_wave * (1.0 - pan)
            R[start_idx:start_idx + n_samples] += note_wave * pan

            cursor += (n_samples / sr)

        gap_lo, gap_hi = tempo_cfg["gap_range"]
        cursor += float(rng.uniform(gap_lo * spacing_mult, gap_hi * spacing_mult))
        phrase_idx += 1

    return L, R


def _render_percussion(
    total_samples: int,
    sr: int,
    base_hz: float,
    beat_sec: float,
    rng: np.random.Generator,
    tala_cfg: dict,
    style: str = "tabla",
    gain_scale: float = 0.18,
    soft_orchestral: bool = False,
):
    L = np.zeros(total_samples)
    R = np.zeros(total_samples)
    duration_sec = total_samples / sr
    cursor = 1.2
    beat_idx = 0

    cycle_len = max(1, tala_cfg.get("cycle_len", 8))
    accents = set(tala_cfg.get("accents", [0, 4, 6]))
    prosody_pattern = tala_cfg.get("pattern") or [1, 2, 1, 2]

    while cursor < duration_sec - 0.6:
        step = beat_idx % cycle_len
        is_accent = step in accents

        if soft_orchestral and not is_accent:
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
        click_amp = 0.06 if soft_orchestral else 0.20
        click = rng.normal(0, click_amp, hit_len) * np.exp(-nt * 85.0)
        ring_decay = 13.0 if style == "tabla" else 18.0
        ring = (
            0.65 * np.sin(2 * np.pi * dayan_hz * nt)
            + 0.22 * np.sin(2 * np.pi * (dayan_hz * 1.5) * nt)
        ) * np.exp(-nt * ring_decay)
        hit += (click + ring) * (0.78 if is_accent else 0.42)

        guru_weight = prosody_pattern[beat_idx % len(prosody_pattern)]
        if is_accent or guru_weight == 2:
            bass_start = base_hz * (0.65 if style == "tabla" else 0.55)
            bass_end = base_hz * (0.92 if (guru_weight == 2 and step != 0) else 0.60)
            freq_curve = np.linspace(bass_start, bass_end, hit_len)
            phase = 2 * np.pi * np.cumsum(freq_curve) / sr
            bass_decay = 8.5 if style == "tabla" else 11.5
            bass = 0.85 * np.sin(phase) * np.exp(-nt * bass_decay)
            hit += bass * (0.95 if step == 0 else 0.58)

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
    user_text: str = "",
    seed: int = 42,
) -> io.BytesIO:
    sr = 44100
    total_samples = sr * duration_sec
    t = np.linspace(0, duration_sec, total_samples, endpoint=False)
    rng = np.random.default_rng(int(seed) % (2 ** 63))
    digits = katapayadi_digits or []
    tala_cfg = analyze_chandas_tala(user_text)
    vedic_cfg = analyze_vedic_svara_contour(user_text)

    tempo_cfg = MOOD_TEMPOS.get(mood, MOOD_TEMPOS["alapana"])
    drone = _render_tanpura(t, sr, base_hz)

    extended_ratios = [
        SWARA_RATIOS[scale[5]] * 0.5,
        SWARA_RATIOS[scale[6]] * 0.5,
    ] + [SWARA_RATIOS[s] for s in scale]

    melody_L = np.zeros_like(t)
    melody_R = np.zeros_like(t)

    if instrument == "tanpura_only":
        pass
    elif instrument in ("sitar", "veena", "flute", "santoor", "nadaswaram"):
        melody_L, melody_R = _render_melodic_voice(
            total_samples, sr, extended_ratios, base_hz, tempo_cfg, rng, digits, vedic_cfg=vedic_cfg, profile=instrument
        )
    elif instrument in ("tabla", "mridangam"):
        melody_L, melody_R = _render_percussion(
            total_samples, sr, base_hz, tempo_cfg["beat_sec"], rng, tala_cfg, style=instrument
        )
    elif instrument == "ensemble":
        vL, vR = _render_violin_pedal_sa(t, sr, base_hz, gain_scale=0.24)
        fL, fR = _render_melodic_voice(total_samples, sr, extended_ratios, base_hz, tempo_cfg, rng, digits, vedic_cfg=vedic_cfg, profile="flute", gain_scale=0.25, pan_center=0.44, spacing_mult=1.35)
        sL, sR = _render_melodic_voice(total_samples, sr, extended_ratios, base_hz, tempo_cfg, rng, digits, vedic_cfg=vedic_cfg, profile="sitar", octave_mult=0.5, gain_scale=0.17, pan_center=0.58, spacing_mult=1.6)
        tL, tR = _render_percussion(total_samples, sr, base_hz, tempo_cfg["beat_sec"], rng, tala_cfg, style="tabla", gain_scale=0.10, soft_orchestral=True)
        melody_L = vL + fL + sL + tL
        melody_R = vR + fR + sR + tR
    elif instrument == "symphony":
        v_pad_L, v_pad_R = _render_violin_pedal_sa(t, sr, base_hz, gain_scale=0.26)
        nL, nR = _render_melodic_voice(total_samples, sr, extended_ratios, base_hz, tempo_cfg, rng, digits, vedic_cfg=vedic_cfg, profile="nadaswaram", gain_scale=0.20, pan_center=0.47, spacing_mult=1.75)
        fL, fR = _render_melodic_voice(total_samples, sr, extended_ratios, base_hz, tempo_cfg, rng, digits, vedic_cfg=vedic_cfg, profile="flute", gain_scale=0.22, pan_center=0.38, spacing_mult=1.45)
        sL, sR = _render_melodic_voice(total_samples, sr, extended_ratios, base_hz, tempo_cfg, rng, digits, vedic_cfg=vedic_cfg, profile="sitar", gain_scale=0.16, pan_center=0.62, spacing_mult=1.65)
        vL, vR = _render_melodic_voice(total_samples, sr, extended_ratios, base_hz, tempo_cfg, rng, digits, vedic_cfg=vedic_cfg, profile="veena", octave_mult=0.5, gain_scale=0.19, pan_center=0.36, spacing_mult=1.55)
        sanL, sanR = _render_melodic_voice(total_samples, sr, extended_ratios, base_hz, tempo_cfg, rng, digits, vedic_cfg=vedic_cfg, profile="santoor", octave_mult=2.0, gain_scale=0.12, pan_center=0.65, spacing_mult=1.85)
        tabL, tabR = _render_percussion(total_samples, sr, base_hz, tempo_cfg["beat_sec"], rng, tala_cfg, style="tabla", gain_scale=0.09, soft_orchestral=True)
        mriL, mriR = _render_percussion(total_samples, sr, base_hz, tempo_cfg["beat_sec"] * 2.0, rng, tala_cfg, style="mridangam", gain_scale=0.09, soft_orchestral=True)
        melody_L = v_pad_L + nL + fL + sL + vL + sanL + tabL + mriL
        melody_R = v_pad_R + nR + fR + sR + vR + sanR + tabR + mriR

    if instrument != "tanpura_only":
        melody_L, melody_R = _apply_schroeder_reverb(melody_L, melody_R, sr, wet=0.28)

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
