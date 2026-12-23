/* Akṣaranāda — अक्षरनादः | Frontend Engine (v6.11 Synced — Kāraka-to-SVO + Background PWA & Non-Stop Mode) */
const API_BASE_URL = "https://katapayadi-api.onrender.com";

const DEFAULT_MANTRA = {
  devanagari: "अन्तरिक्षेण पतति विश्वा रूपावचाकशत् ।\nमुनिर्देवस्यदेवस्य सौकृत्याय सखा हितः ॥",
  translit: "Antarikṣeṇa patati viśvā rūpāvacākaśat |\nMunirdevasyadevasya saukṛtyāya sakhā hitaḥ ||",
  meaning: "Meaning (Ṛgveda 10.136.4): He flies through the mid-space of the cosmos (antarikṣeṇa patati), looking down upon all forms; the silent sage (Muni) is the friend of every cosmic force, moving with the winds."
};

const LOCAL_SACRED_FALLBACKS = [
  {
    source: "Ṛgveda 1.1.1 (Agni Sūkta — Accented)",
    devanagari: "अ॒ग्निमी॑ळे पु॒रोहि॑तं य॒ज्ञस्य॑ दे॒वमृ॒त्विज॑म् । होता॑रं रत्न॒धात॑मम् ॥",
    iast: "Agnim īḷe purohitaṁ yajñasya devam ṛtvijam | Hotāraṁ ratnadhātamam ||",
    translation: "I praise Agni, the household priest, the divine minister of the sacrifice, the invoker who bestows supreme treasure."
  },
  {
    source: "Ṛgveda 10.129.1 (Nāsadīya Sūkta — Accented)",
    devanagari: "नास॑दासी॒न्नो सदा॑सीत्त॒दानीं॒ नासी॒द्रजो॒ नो व्यो॑मा प॒रो यत् ।",
    iast: "Nāsad āsīn no sad āsīt tadānīṁ nāsīd rajo no vyomā paro yat |",
    translation: "Then was not non-existent nor existent: there was no realm of air, no sky beyond it."
  },
  {
    source: "Bhagavad Gītā 6.12 (Dhyāna Yoga)",
    devanagari: "तत्रैकाग्रं मनः कृत्वा यतचित्तेन्द्रियक्रियः । उपविश्यासने युञ्ज्याद्योगमात्मविशुद्धये ॥",
    iast: "Tatraikāgraṁ manaḥ kṛtvā yatacittendriyakriyaḥ | Upaviśyāsane yuñjyād yogam ātmaviśuddhaye ||",
    translation: "Seated there on the seat, making the mind one-pointed and restraining the activities of thought and senses, let him practice yoga for self-purification."
  },
  {
    source: "Bhagavad Gītā 2.47 (Sāṅkhya Yoga)",
    devanagari: "कर्मण्येवाधिकारस्ते मा फलेषु कदाचन । मा कर्मफलहेतुर्भूर्मा ते सङ्गोऽस्त्वकर्मणि ॥",
    iast: "Karmaṇy evādhikāras te mā phaleṣu kadācana | Mā karmaphalahetur bhūr mā te saṅgo 'stv akarmaṇi ||",
    translation: "Your right is to perform your duty alone, never to its fruits; let not the fruit of action be your motive, nor cling to inaction."
  }
];

async function fetchRandomSacredVerse(corpus = "any") {
  const btn = document.getElementById("randomVerseBtn");
  const status = document.getElementById("statusBar");
  if (btn) {
    btn.disabled = true;
    btn.textContent = "Fetching Verse...";
  }
  status.textContent = "Pulling random sacred verse from Ṛgveda / Bhagavad Gītā API...";

  let chosen = null;
  try {
    const controller = new AbortController();
    const tid = setTimeout(() => controller.abort(), 12000);
    const res = await fetch(`${API_BASE_URL}/api/random-verse?corpus=${encodeURIComponent(corpus)}`, {
      signal: controller.signal
    });
    clearTimeout(tid);
    if (res.ok) {
      chosen = await res.json();
    }
  } catch (e) {
    console.warn("Remote random verse fallback triggered:", e);
  }

  if (!chosen || !chosen.devanagari) {
    chosen = LOCAL_SACRED_FALLBACKS[Math.floor(Math.random() * LOCAL_SACRED_FALLBACKS.length)];
  }

  const mainInput = document.getElementById("nameInput");
  mainInput.value = chosen.devanagari;

  const devEl = document.getElementById("mantraDevanagari");
  const transEl = document.getElementById("mantraTranslit");
  const meanEl = document.getElementById("mantraMeaning");
  if (devEl) devEl.textContent = chosen.devanagari;
  if (transEl) {
    transEl.style.display = "block";
    transEl.textContent = chosen.iast || "";
  }
  if (meanEl) {
    meanEl.innerHTML = `<strong>${chosen.source || "Sacred Verse"}:</strong> ${chosen.translation || ""}`;
  }

  updateRagaDisplay(true);
  status.textContent = `Loaded ${chosen.source || "Sacred Verse"} into Analyzer`;

  if (btn) {
    btn.disabled = false;
    btn.textContent = "Load Random Sacred Verse";
  }
}

let illusionRunning = true;
let illusionPhase = 0;
let customImageObjectUrl = null;
let torusLUT = null;

function initTorusLUT(w, h) {
  const size = w * h;
  const bandCoord = new Float32Array(size);
  const dirSign = new Float32Array(size);
  const cx = w * 0.5;
  const cy = h * 0.34;

  for (let py = 0; py < h; py++) {
    const ny = (py - cy) / (h * 0.5);
    const yNorm = py / h;
    const pillarHalfW = 0.135 + 0.62 * Math.pow(Math.max(0, yNorm), 1.95);

    for (let px = 0; px < w; px++) {
      const idx = py * w + px;
      const nx = (px - cx) / (w * 0.5);

      if (Math.abs(nx) < pillarHalfW && yNorm > 0.04) {
        const u = nx / pillarHalfW;
        const arch = Math.sqrt(Math.max(0, 1 - u * u)) * 0.065;
        const depth = Math.pow(yNorm, 0.72) * 16.0 - arch * 12.0;
        bandCoord[idx] = depth;
        dirSign[idx] = 1.0;
      } else {
        const r = Math.hypot(nx * 0.92, ny * 1.15);
        const theta = Math.atan2(ny, nx);
        const warp = 0.14 * Math.cos(theta * 2.0);
        const toroid = Math.log(Math.max(0.04, r + warp)) * 8.5;
        bandCoord[idx] = toroid;
        dirSign[idx] = -1.0;
      }
    }
  }
  torusLUT = { w, h, bandCoord, dirSign };
}

function renderCosmicTorusFrame() {
  try {
    const canvas = document.getElementById("torusCanvas");
    if (!canvas || canvas.style.display === "none") return;
    const w = canvas.width;
    const h = canvas.height;
    if (!torusLUT || torusLUT.w !== w || torusLUT.h !== h) {
      initTorusLUT(w, h);
    }

    const ctx = canvas.getContext("2d");
    const imgData = ctx.createImageData(w, h);
    const data = imgData.data;
    const { bandCoord, dirSign } = torusLUT;
    const total = w * h;

    for (let i = 0; i < total; i++) {
      const phase = bandCoord[i] + dirSign[i] * illusionPhase;
      const s = Math.sin(phase * Math.PI);
      const t = Math.max(0, Math.min(1, (s + 0.16) / 0.32));
      const smooth = t * t * (3 - 2 * t);

      const p = i * 4;
      data[p]     = 10 + smooth * 238;
      data[p + 1] = 12 + smooth * 238;
      data[p + 2] = 18 + smooth * 234;
      data[p + 3] = 255;
    }

    ctx.putImageData(imgData, 0, 0);

    if (illusionRunning) {
      illusionPhase += 0.024;
      requestAnimationFrame(renderCosmicTorusFrame);
    }
  } catch (e) {
    console.error("Torus render error:", e);
  }
}

function toggleIllusionMotion() {
  illusionRunning = !illusionRunning;
  document.getElementById("illusionMotionBtn").textContent = illusionRunning ? "Pause Loop" : "Resume Loop";
  if (illusionRunning) {
    renderCosmicTorusFrame();
  }
}

function toggleCustomDrawer() {
  document.getElementById("customDrawer").classList.toggle("open");
}

function handleCustomImageUpload(event) {
  const file = event.target.files && event.target.files[0];
  if (!file) return;
  if (customImageObjectUrl) {
    URL.revokeObjectURL(customImageObjectUrl);
  }
  customImageObjectUrl = URL.createObjectURL(file);
  const canvas = document.getElementById("torusCanvas");
  const img = document.getElementById("customVisualImg");
  canvas.style.display = "none";
  img.src = customImageObjectUrl;
  img.style.display = "block";
  document.getElementById("statusBar").textContent = `Loaded custom visual focus image: ${file.name}`;
}

function applyCustomText() {
  const customVerse = document.getElementById("customVerseInput").value.trim();
  const customMeaning = document.getElementById("customMeaningInput").value.trim();
  const devEl = document.getElementById("mantraDevanagari");
  const transEl = document.getElementById("mantraTranslit");
  const meanEl = document.getElementById("mantraMeaning");

  if (customVerse) {
    devEl.textContent = customVerse;
    transEl.style.display = "none";
    meanEl.textContent = customMeaning || "Custom meditation focus text";
  } else {
    devEl.textContent = DEFAULT_MANTRA.devanagari;
    transEl.style.display = "block";
    transEl.textContent = DEFAULT_MANTRA.translit;
    meanEl.textContent = customMeaning || DEFAULT_MANTRA.meaning;
  }
}

function resetVisualPortal() {
  if (customImageObjectUrl) {
    URL.revokeObjectURL(customImageObjectUrl);
    customImageObjectUrl = null;
  }
  document.getElementById("customImageInput").value = "";
  document.getElementById("customVerseInput").value = "";
  document.getElementById("customMeaningInput").value = "";

  const canvas = document.getElementById("torusCanvas");
  const img = document.getElementById("customVisualImg");
  img.style.display = "none";
  img.src = "";
  canvas.style.display = "block";

  applyCustomText();
  if (!illusionRunning) {
    illusionRunning = true;
    document.getElementById("illusionMotionBtn").textContent = "Pause Loop";
  }
  renderCosmicTorusFrame();
  document.getElementById("statusBar").textContent = "Restored default Cosmic Torus Illusion & Ṛgveda 10.136.4";
}

const CHAKRAS = [
  "Indu", "Netra", "Agni", "Veda", "Bana", "Rutu",
  "Rishi", "Vasu", "Brahma", "Disi", "Rudra", "Aditya"
];

const MELAKARTAS = [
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
];

const SEMITONE_RATIOS = [1, 16/15, 9/8, 6/5, 5/4, 4/3, 45/32, 3/2, 8/5, 5/3, 9/5, 15/8, 2];

const ROMAN_MAP = [
  ["kh", 2, "Ka-varga"], ["gh", 4, "Ka-varga"], ["ch", 6, "Ka-varga"], ["jh", 8, "Ka-varga"],
  ["ṭh", 2, "Ṭa-varga"], ["ḍh", 4, "Ṭa-varga"], ["th", 7, "Ṭa-varga"], ["dh", 9, "Ṭa-varga"],
  ["ph", 2, "Pa-varga"], ["bh", 4, "Pa-varga"], ["sh", 6, "Ya-varga"], ["ṣ", 6, "Ya-varga"], ["ś", 5, "Ya-varga"],
  ["k", 1, "Ka-varga"], ["g", 3, "Ka-varga"], ["ṅ", 5, "Ka-varga"],
  ["c", 6, "Ka-varga"], ["j", 8, "Ka-varga"], ["ñ", 0, "Ka-varga"],
  ["ṭ", 1, "Ṭa-varga"], ["ḍ", 3, "Ṭa-varga"], ["ṇ", 5, "Ṭa-varga"],
  ["t", 6, "Ṭa-varga"], ["d", 8, "Ṭa-varga"], ["n", 0, "Ṭa-varga"],
  ["p", 1, "Pa-varga"], ["b", 3, "Pa-varga"], ["m", 5, "Pa-varga"],
  ["y", 1, "Ya-varga"], ["r", 2, "Ya-varga"], ["l", 3, "Ya-varga"], ["v", 4, "Ya-varga"], ["w", 4, "Ya-varga"],
  ["s", 7, "Ya-varga"], ["h", 8, "Ya-varga"], ["ḷ", 9, "Ya-varga"]
];

const INDIC_CONSONANTS = {
  "क":1,"ख":2,"ग":3,"घ":4,"ङ":5,"च":6,"छ":7,"ज":8,"झ":9,"ञ":0,"ट":1,"ठ":2,"ड":3,"ढ":4,"ण":5,"त":6,"थ":7,"द":8,"ध":9,"न":0,"प":1,"फ":2,"ब":3,"भ":4,"म":5,"य":1,"र":2,"ल":3,"व":4,"श":5,"ष":6,"स":7,"ह":8,"ळ":9,
  "ಕ":1,"ಖ":2,"ಗ":3,"ಘ":4,"ಙ":5,"ಚ":6,"ಛ":7,"ಜ":8,"ಝ":9,"ಞ":0,"ಟ":1,"ಠ":2,"ಡ":3,"ಢ":4,"ಣ":5,"ತ":6,"ಥ":7,"ದ":8,"ಧ":9,"ನ":0,"ಪ":1,"ಫ":2,"ಬ":3,"ಭ":4,"ಮ":5,"ಯ":1,"ರ":2,"ಲ":3,"ವ":4,"ಶ":5,"ಷ":6,"ಸ":7,"ಹ":8,"ಳ":9,
  "க":1,"ங":5,"ச":6,"ஜ":8,"ஞ":0,"ட":1,"ண":5,"த":6,"ந":0,"ன":0,"ப":1,"ம":5,"ய":1,"ர":2,"ற":2,"ல":3,"ள":9,"ழ":9,"வ":4,"ஶ":5,"ஷ":6,"ஸ":7,"ஹ":8,
  "క":1,"ఖ":2,"గ":3,"ఘ":4,"ఙ":5,"చ":6,"ఛ":7,"జ":8,"ఝ":9,"ఞ":0,"ట":1,"ఠ":2,"డ":3,"ఢ":4,"ణ":5,"త":6,"థ":7,"ద":8,"ధ":9,"న":0,"ప":1,"ఫ":2,"బ":3,"భ":4,"మ":5,"య":1,"ర":2,"ల":3,"వ":4,"శ":5,"ష":6,"స":7,"హ":8,"ళ":9,
  "ക":1,"ഖ":2,"ഗ":3,"ഘ":4,"ങ":5,"ച":6,"ഛ":7,"ജ":8,"ഝ":9,"ഞ":0,"ട":1,"ഠ":2,"ഡ":3,"ഢ":4,"ണ":5,"ത":6,"ഥ":7,"ദ":8,"ധ":9,"ന":0,"പ":1,"ഫ":2,"ബ":3,"ഭ":4,"മ":5,"യ":1,"ര":2,"റ":2,"ല":3,"ള":9,"ഴ":9,"വ":4,"ശ":5,"ഷ":6,"സ":7,"ഹ":8
};
const VIRAMAS = new Set(["्", "್", "்", "్", "്"]);
const VEDIC_SVARA_MARKS = {
  "\u0951": "Udātta",
  "\u0952": "Anudātta",
  "\u1CDA": "Dīrgha Svarita",
  "\u1CDB": "Trisvarita"
};
const LONG_VOWEL_CHARS = new Set([
  "आ","ई","ऊ","ऋ","ॠ","ए","ऐ","ओ","औ","ा","ी","ू","ॄ","े","ै","ो","ौ","ं","ः",
  "ಆ","ಈ","ಊ","ಏ","ಐ","ಓ","ಔ","ಾ","ೀ","ೂ","ೇ","ೈ","ೋ","ೌ","ಂ","ಃ",
  "ஆ","ஈ","ஊ","ஏ","ஐ","ஓ","ஔ","ா","ீ","ூ","ே","ை","ோ","ௌ","ஃ",
  "ఆ","ఈ","ఊ","ఏ","ఐ","ఓ","ఔ","ా","ీ","ూ","ే","ై","ో","ౌ","ం","ః",
  "ആ","ഈ","ഊ","ഏ","ഐ","ഓ","ഔ","ാ","ീ","ൂ","േ","ൈ","ോ","ൗ","ം","ഃ"
]);
const STANDALONE_VOWELS = new Set([
  "अ","आ","इ","ई","उ","ऊ","ऋ","ॠ","ए","ऐ","ओ","औ","अं","अः","ा","ि","ी","ु","ू","ृ","े","ै","ो","ौ","ं","ः","ऽ",
  "ಅ","ಆ","ಇ","ಈ","ಉ","ಊ","ಋ","ಎ","ಏ","ಐ","ಒ","ಓ","ಔ","ಾ","ಿ","ೀ","ು","ೂ","ೃ","ೆ","ೇ","ೈ","ೊ","ೋ","ೌ","ಂ","ಃ",
  "அ","ஆ","இ","ஈ","உ","ஊ","எ","ஏ","ஐ","ஒ","ஓ","ஔ","ா","ி","ீ","ு","ூ","ெ","ே","ை","ொ","ோ","ௌ","ஃ",
  "అ","ఆ","ఇ","ఈ","ఉ","ఊ","ఋ","ఎ","ఏ","ఐ","ఒ","ఓ","ఔ","ా","ి","ీ","ు","ూ","ృ","ె","ే","ై","ొ","ో","ౌ","ం","ః",
  "അ","ആ","ഇ","ഈ","ഉ","ഊ","ഋ","എ","ഏ","ഐ","ഒ","ഓ","ഔ","ാ","ി","ീ","ു","ൂ","ൃ","െ","േ","ൈ","ൊ","ോ","ൌ","ം","ഃ"
]);

function getIndicVarga(ch) {
  const kaGroup = new Set(["क","ख","ग","घ","ङ","च","छ","ज","झ","ञ","ಕ","ಖ","ಗ","ಘ","ಙ","ಚ","ಛ","ಜ","ಝ","ಞ","க","ங","ச","ஜ","ஞ","క","ఖ","గ","ఘ","ఙ","చ","ఛ","జ","ఝ","ఞ","ക","ഖ","ഗ","ഘ","ങ","ച","ഛ","ജ","ഝ","ഞ"]);
  const taGroup = new Set(["ट","ठ","ड","ढ","ण","त","थ","द","ध","न","ಟ","ಠ","ಡ","ಢ","ಣ","ತ","ಥ","ದ","ಧ","ನ","ட","ண","த","ந","ன","ట","ఠ","డ","ఢ","ణ","త","థ","ద","ధ","న","ട","ഠ","ഡ","ഢ","ണ","ത","ഥ","ദ","ധ","ന"]);
  const paGroup = new Set(["प","फ","ब","भ","म","ಪ","ಫ","ಬ","ಭ","ಮ","ப","ம","ప","ఫ","బ","భ","మ","പ","ഫ","ബ","ഭ","മ"]);
  if (kaGroup.has(ch)) return "Ka-varga";
  if (taGroup.has(ch)) return "Ṭa-varga";
  if (paGroup.has(ch)) return "Pa-varga";
  return "Ya-varga";
}

function analyzeVedicSvaraContour(input) {
  const text = (input || "").trim();
  const chars = Array.from(text);
  const events = [];
  let udatta = 0;
  let anudatta = 0;
  let svarita = 0;

  for (let i = 0; i < chars.length; i++) {
    const ch = chars[i];
    if (ch in VEDIC_SVARA_MARKS) {
      const label = VEDIC_SVARA_MARKS[ch];
      if (label === "Anudātta") {
        anudatta++;
        events.push({ svara: "Anudātta", indices: [6] });
      } else if (label === "Udātta") {
        udatta++;
        events.push({ svara: "Udātta", indices: [4] });
      } else {
        svarita++;
        events.push({ svara: label, indices: [1, 0] });
      }
    }
  }

  const hasVedicSvara = events.length > 0;
  const phrases = [];
  if (hasVedicSvara) {
    let cur = [0];
    for (const ev of events) {
      cur.push(...ev.indices);
      if (cur.length >= 4) {
        phrases.push(cur.slice(0, 5));
        cur = [cur[cur.length - 1]];
      }
    }
    if (cur.length > 1) {
      if (cur[cur.length - 1] !== 0) cur.push(0);
      phrases.push(cur);
    }
  }

  return {
    hasVedicSvara,
    udatta,
    anudatta,
    svarita,
    phrases,
    summary: hasVedicSvara
      ? `Vedic Svara Active (${udatta} Udātta • ${anudatta} Anudātta • ${svarita} Svarita)`
      : "Prosody: Unmarked Classical Contour"
  };
}

function analyzeChandasTala(input) {
  const text = (input || "").trim();
  if (!text) return { talaName: "Adi Tala (8-beat)", cycleLen: 8, accents: [0, 4, 6], pattern: [1, 2, 1, 2] };

  const chars = Array.from(text);
  const weights = [];
  const hasIndic = chars.some(ch => ch in INDIC_CONSONANTS || LONG_VOWEL_CHARS.has(ch));

  if (hasIndic) {
    for (let i = 0; i < chars.length; i++) {
      const ch = chars[i];
      if (ch in INDIC_CONSONANTS) {
        if (i + 1 < chars.length && VIRAMAS.has(chars[i + 1])) {
          if (weights.length > 0) weights[weights.length - 1] = 2;
          continue;
        }
        const isGuru = (i + 1 < chars.length && LONG_VOWEL_CHARS.has(chars[i + 1])) ||
                       (i + 2 < chars.length && LONG_VOWEL_CHARS.has(chars[i + 2]));
        weights.push(isGuru ? 2 : 1);
      }
    }
  } else {
    const syls = text.toLowerCase().match(/[bcdfghjklmnpqrstvwxyzṭḍṇṅñśṣḷ]*[aeiouāīūṛṝeo]+(?:[ṃḥ]|[bcdfghjklmnpqrstvwxyzṭḍṇṅñśṣḷ](?![aeiouāīūṛṝeo]))?/g) || [];
    for (const s of syls) {
      const isGuru = /[āīūṝeoṃḥ]/.test(s) || (s.match(/[bcdfghjklmnpqrstvwxyzṭḍṇṅñśṣḷ]/g) || []).length >= 2;
      weights.push(isGuru ? 2 : 1);
    }
  }

  if (!weights.length) {
    return { talaName: "Adi Tala (8-beat)", cycleLen: 8, accents: [0, 4, 6], pattern: [1, 2, 1, 2] };
  }

  const totalMatras = weights.reduce((a, b) => a + b, 0);
  if (totalMatras % 3 === 0 && totalMatras % 6 !== 0) {
    return { talaName: "Rupaka Tala (3-beat)", cycleLen: 3, accents: [0, 1], pattern: weights.slice(0, 12) };
  } else if (totalMatras % 7 === 0) {
    return { talaName: "Misra Chapu (7-beat)", cycleLen: 7, accents: [0, 3, 5], pattern: weights.slice(0, 14) };
  }
  return { talaName: "Adi Tala (8-beat)", cycleLen: 8, accents: [0, 4, 6], pattern: weights.slice(0, 16) };
}

function decodeKatapayadi(input) {
  const cleaned = (input || "").trim();
  if (!cleaned) {
    return {
      ragaNum: 29,
      rawNum: 29,
      reversedStr: "29",
      digits: [2, 9],
      tokens: [{ token: "Default", digit: 29, status: "active", varga: "Raga #29", note: "Default" }],
      reversedText: "Reversed Value (2 digits): 29"
    };
  }

  const digitsOnly = cleaned.replace(/\D/g, "");
  const strippedCheck = cleaned.replace(/[\s\-/.]/g, "");
  if (digitsOnly && digitsOnly.length === strippedCheck.length) {
    const bigVal = BigInt(digitsOnly);
    const ragaNum = Number(((bigVal - 1n) % 72n) + 1n);
    const rawNum = Number(bigVal % 1000000000n);
    const digits = digitsOnly.split("").map(Number);
    const tokens = digits.map(d => ({ token: String(d), digit: d, status: "active", varga: "Digit", note: "Direct numeric digit" }));
    const formattedVal = digitsOnly.length <= 18 ? bigVal.toLocaleString() : digitsOnly;
    return {
      ragaNum,
      rawNum,
      reversedStr: digitsOnly,
      digits,
      tokens,
      reversedText: `Numeric Value (${digitsOnly.length} digits): ${formattedVal}`
    };
  }

  const chars = Array.from(cleaned);
  const hasIndic = chars.some(ch => ch in INDIC_CONSONANTS || ch in VEDIC_SVARA_MARKS);
  const tokens = [];
  const activeDigits = [];

  if (hasIndic) {
    for (let i = 0; i < chars.length; i++) {
      const ch = chars[i];
      if (ch in INDIC_CONSONANTS) {
        if (i + 1 < chars.length && VIRAMAS.has(chars[i + 1])) {
          tokens.push({
            token: ch + chars[i + 1],
            digit: null,
            status: "dropped",
            varga: getIndicVarga(ch),
            note: `Dropped conjunct consonant (${ch} + halanta): only final consonant of a cluster counts`
          });
          i++;
          continue;
        }
        const val = INDIC_CONSONANTS[ch];
        activeDigits.push(val);
        tokens.push({
          token: ch,
          digit: val,
          status: "active",
          varga: getIndicVarga(ch),
          note: `Active consonant ${ch} = ${val} (${getIndicVarga(ch)})`
        });
      } else if (ch in VEDIC_SVARA_MARKS) {
        const svaraName = VEDIC_SVARA_MARKS[ch];
        tokens.push({
          token: "◌" + ch,
          digit: null,
          status: "svara",
          varga: svaraName,
          note: `Vedic pitch accent (${svaraName}): shapes melodic pitch contour with zero Kaṭapayādi digit weight`
        });
      } else if (STANDALONE_VOWELS.has(ch)) {
        tokens.push({
          token: ch,
          digit: null,
          status: "vowel",
          varga: "Svara / 0",
          note: `Vowel / Ayogavāha (${ch}): carries no numeric weight in Kaṭapayādi`
        });
      }
    }
  } else {
    const text = cleaned.toLowerCase();
    let i = 0;
    while (i < text.length) {
      let matched = false;
      for (const [token, val, varga] of ROMAN_MAP) {
        if (text.startsWith(token, i)) {
          activeDigits.push(val);
          tokens.push({
            token,
            digit: val,
            status: "active",
            varga,
            note: `Roman consonant '${token}' = ${val} (${varga})`
          });
          i += token.length;
          matched = true;
          break;
        }
      }
      if (!matched) {
        const ch = text[i];
        if (/[aeiouāīūṛṝṃḥ]/.test(ch)) {
          tokens.push({
            token: ch,
            digit: null,
            status: "vowel",
            varga: "Vowel / 0",
            note: `Vowel '${ch}': unmapped phonetic carrier`
          });
        }
        i++;
      }
    }
  }

  if (!activeDigits.length) {
    return {
      ragaNum: 29,
      rawNum: 29,
      reversedStr: "29",
      digits: [2, 9],
      tokens,
      reversedText: "Reversed Value (2 digits): 29"
    };
  }

  const reversedStr = activeDigits.slice().reverse().join("");
  const bigVal = BigInt(reversedStr);
  const ragaNum = Number(((bigVal - 1n) % 72n) + 1n);
  const rawNum = Number(bigVal % 1000000000n);
  const formattedVal = reversedStr.length <= 18 ? bigVal.toLocaleString() : reversedStr;

  return {
    ragaNum,
    rawNum,
    reversedStr,
    digits: activeDigits,
    tokens,
    reversedText: `Reversed Value (${reversedStr.length} digits): ${formattedVal}`
  };
}

function renderAksaraDecompositionGrid(tokens) {
  const grid = document.getElementById("aksaraGrid");
  if (!grid) return;
  grid.innerHTML = "";
  const activeDigitSet = new Set();

  tokens.forEach(item => {
    const cell = document.createElement("div");
    if (item.status === "active") {
      cell.className = "aksara-cell active-consonant";
      activeDigitSet.add(String(item.digit));
      cell.innerHTML = `<span class="ak-char">${item.token}</span><span class="ak-digit">${item.digit}</span><span class="ak-varga">${item.varga}</span>`;
    } else if (item.status === "svara") {
      cell.className = "aksara-cell vedic-svara";
      cell.innerHTML = `<span class="ak-char">${item.token}</span><span class="ak-digit">svara</span><span class="ak-varga">${item.varga}</span>`;
    } else if (item.status === "dropped") {
      cell.className = "aksara-cell dropped-conjunct";
      cell.innerHTML = `<span class="ak-char">${item.token}</span><span class="ak-digit">halanta</span><span class="ak-varga">dropped</span>`;
    } else {
      cell.className = "aksara-cell zero-vowel";
      cell.innerHTML = `<span class="ak-char">${item.token}</span><span class="ak-digit">—</span><span class="ak-varga">vowel</span>`;
    }
    cell.title = item.note;
    grid.appendChild(cell);
  });

  document.querySelectorAll("#varnamalaTable td[data-digit]").forEach(td => {
    td.classList.toggle("cell-hit", activeDigitSet.has(td.dataset.digit));
  });
}

function toggleVarnamalaMatrix() {
  document.getElementById("matrixDrawer").classList.toggle("open");
}

function computePersonalSonicShruti(ragaNum, rawNum) {
  const fullCycles = Math.floor(rawNum / 72);
  const twelfthOctaveHz = ragaNum * 4096;
  let tonicHz = ragaNum;
  while (tonicHz < 110) {
    tonicHz *= 2;
  }
  const octaves = [0.5, 1, 2, 4, 8].map(m => Number((tonicHz * m).toFixed(2)));
  return {
    fullCycles,
    twelfthOctaveHz,
    tonicHz: Number(tonicHz.toFixed(2)),
    octaves
  };
}

function getRagaDetails(num) {
  const idx = Math.max(0, Math.min(71, num - 1));
  const chakraIdx = Math.floor(idx / 6);
  const posInChakra = idx % 6;
  const m = chakraIdx < 6 ? 1 : 2;
  const rgPairs = [[1, 1], [1, 2], [1, 3], [2, 2], [2, 3], [3, 3]];
  const [r, g] = rgPairs[chakraIdx % 6];
  const [d, n] = rgPairs[posInChakra];

  const rSemi = r === 1 ? 1 : (r === 2 ? 2 : 3);
  const gSemi = g === 1 ? 2 : (g === 2 ? 3 : 4);
  const mSemi = m === 1 ? 5 : 6;
  const dSemi = d === 1 ? 8 : (d === 2 ? 9 : 10);
  const nSemi = n === 1 ? 9 : (n === 2 ? 10 : 11);

  return {
    number: idx + 1,
    name: MELAKARTAS[idx],
    chakraNumber: chakraIdx + 1,
    chakraName: CHAKRAS[chakraIdx],
    swaraText: `S R${r} G${g} M${m} P D${d} N${n} S'`,
    semitones: [0, rSemi, gSemi, mSemi, 7, dSemi, nSemi, 12]
  };
}

const DIGIT_CONSONANT_CHOICES = {
  "1": ["क (ka)", "ट (ṭa)", "प (pa)", "य (ya)"],
  "2": ["ख (kha)", "ठ (ṭha)", "फ (pha)", "र (ra)"],
  "3": ["ग (ga)", "ड (ḍa)", "ब (ba)", "ल (la)"],
  "4": ["घ (gha)", "ढ (ḍha)", "भ (bha)", "व (va)"],
  "5": ["ङ (ṅa)", "ण (ṇa)", "म (ma)", "श (śa)"],
  "6": ["च (ca)", "त (ta)", "ष (ṣa)"],
  "7": ["छ (cha)", "थ (tha)", "स (sa)"],
  "8": ["ज (ja)", "द (da)", "ह (ha)"],
  "9": ["झ (jha)", "ध (dha)", "ळ (ḷa)"],
  "0": ["ञ (ña)", "न (na)"]
};

const SANSKRIT_MORPHOLOGICAL_LEXICON = [
  { dev: "धीः सुधीः कः नु अपि नः अरिः", iast: "dhīḥ sudhīḥ kaḥ nu api naḥ ariḥ", pos: "Sutra", vibhakti: "Sutra", sem: "ANY", gloss: "O Wisdom! When one is wise (sudhīḥ), who indeed can ever be our enemy?" },
  { dev: "अहं ब्रह्मास्मि", iast: "Ahaṁ Brahmāsmi", pos: "Sutra", vibhakti: "Sutra", sem: "ANY", gloss: "I am the Infinite Reality (Bṛhadāraṇyaka Up. 1.4.10)" },
  { dev: "तत्त्वमसि", iast: "Tat Tvam Asi", pos: "Sutra", vibhakti: "Sutra", sem: "ANY", gloss: "Thou art That (Chāndogya Up. 6.8.7)" },
  { dev: "सत्यमेव जयते", iast: "Satyameva Jayate", pos: "Sutra", vibhakti: "Sutra", sem: "ANY", gloss: "Truth alone triumphs (Muṇḍaka Up. 3.1.6)" },
  { dev: "योगः कर्मसु कौशलम्", iast: "Yogaḥ Karmasu Kauśalam", pos: "Sutra", vibhakti: "Sutra", sem: "ANY", gloss: "Yoga is excellence in action (Bhagavad Gītā 2.50)" },
  { dev: "रसो वै सः", iast: "Raso Vai Saḥ", pos: "Sutra", vibhakti: "Sutra", sem: "ANY", gloss: "Verily, That Reality is Supreme Bliss (Taittirīya Up. 2.7)" },
  { dev: "प्रज्ञानं ब्रह्म", iast: "Prajñānaṁ Brahma", pos: "Sutra", vibhakti: "Sutra", sem: "ANY", gloss: "Pure consciousness is Brahman (Aitareya Up. 3.3)" },
  { dev: "धीः", iast: "dhīḥ", pos: "Voc", vibhakti: "Voc", sem: "ABSTRACT", gloss: "O Wisdom" },
  { dev: "श्रीः", iast: "śrīḥ", pos: "Voc", vibhakti: "Voc", sem: "ABSTRACT", gloss: "O Auspicious Grace" },
  { dev: "भूः", iast: "bhūḥ", pos: "Voc", vibhakti: "Voc", sem: "ELEMENT_LOC", gloss: "O Mother Earth" },
  { dev: "रामः", iast: "Rāmaḥ", pos: "Nom", vibhakti: "Nom", sem: "ANIMATE", gloss: "Rāma" },
  { dev: "ऋषिः", iast: "ṛṣiḥ", pos: "Nom", vibhakti: "Nom", sem: "ANIMATE", gloss: "the Vedic sage" },
  { dev: "अरिः", iast: "ariḥ", pos: "Nom", vibhakti: "Nom", sem: "ANIMATE", gloss: "the enemy" },
  { dev: "ईशः", iast: "īśaḥ", pos: "Nom", vibhakti: "Nom", sem: "ANIMATE", gloss: "the Lord" },
  { dev: "उमा", iast: "Umā", pos: "Nom", vibhakti: "Nom", sem: "ANIMATE", gloss: "Umā" },
  { dev: "सः", iast: "saḥ", pos: "Nom", vibhakti: "Nom", sem: "ANIMATE", gloss: "He" },
  { dev: "सा", iast: "sā", pos: "Nom", vibhakti: "Nom", sem: "ANIMATE", gloss: "She" },
  { dev: "गौः", iast: "gauḥ", pos: "Nom", vibhakti: "Nom", sem: "SPEECH", gloss: "sacred speech" },
  { dev: "अग्निः", iast: "agniḥ", pos: "Nom", vibhakti: "Nom", sem: "ELEMENT_LOC", gloss: "sacred fire" },
  { dev: "वायुः", iast: "vāyuḥ", pos: "Nom", vibhakti: "Nom", sem: "ELEMENT_LOC", gloss: "the cosmic wind" },
  { dev: "रविः", iast: "raviḥ", pos: "Nom", vibhakti: "Nom", sem: "ELEMENT_LOC", gloss: "the Sun" },
  { dev: "शशी", iast: "śaśī", pos: "Nom", vibhakti: "Nom", sem: "ELEMENT_LOC", gloss: "the Moon" },
  { dev: "शिवः", iast: "Śivaḥ", pos: "Nom", vibhakti: "Nom", sem: "ANIMATE", gloss: "Śiva" },
  { dev: "हरिः", iast: "Hariḥ", pos: "Nom", vibhakti: "Nom", sem: "ANIMATE", gloss: "Hari" },
  { dev: "गुरुः", iast: "Guruḥ", pos: "Nom", vibhakti: "Nom", sem: "ANIMATE", gloss: "the Guru" },
  { dev: "कविः", iast: "kaviḥ", pos: "Nom", vibhakti: "Nom", sem: "ANIMATE", gloss: "the poet-seer" },
  { dev: "मुनिः", iast: "muniḥ", pos: "Nom", vibhakti: "Nom", sem: "ANIMATE", gloss: "the silent sage" },
  { dev: "देवः", iast: "devaḥ", pos: "Nom", vibhakti: "Nom", sem: "ANIMATE", gloss: "the deity" },
  { dev: "अरुणः", iast: "aruṇaḥ", pos: "Nom", vibhakti: "Nom", sem: "ANIMATE", gloss: "the radiant dawn" },
  { dev: "काकः", iast: "kākaḥ", pos: "Nom", vibhakti: "Nom", sem: "ANIMATE", gloss: "the crow" },
  { dev: "कायम्", iast: "kāyam", pos: "Acc", vibhakti: "Acc", sem: "ELEMENT_LOC", gloss: "the body" },
  { dev: "प्राणः", iast: "prāṇaḥ", pos: "Nom", vibhakti: "Nom", sem: "ABSTRACT", gloss: "vital life-breath" },
  { dev: "नादः", iast: "nādaḥ", pos: "Nom", vibhakti: "Nom", sem: "SPEECH", gloss: "primordial resonance" },
  { dev: "वेदः", iast: "vedaḥ", pos: "Nom", vibhakti: "Nom", sem: "SPEECH", gloss: "sacred scripture" },
  { dev: "योगः", iast: "yogaḥ", pos: "Nom", vibhakti: "Nom", sem: "ABSTRACT", gloss: "yoga" },
  { dev: "धर्मः", iast: "dharmaḥ", pos: "Nom", vibhakti: "Nom", sem: "ABSTRACT", gloss: "dharma" },
  { dev: "रागः", iast: "rāgaḥ", pos: "Nom", vibhakti: "Nom", sem: "SPEECH", gloss: "melodic rāga" },
  { dev: "स्वरः", iast: "svaraḥ", pos: "Nom", vibhakti: "Nom", sem: "SPEECH", gloss: "self-luminous note" },
  { dev: "मनः", iast: "manaḥ", pos: "Nom", vibhakti: "Nom", sem: "ABSTRACT", gloss: "the mind" },
  { dev: "तपः", iast: "tapaḥ", pos: "Nom", vibhakti: "Nom", sem: "ABSTRACT", gloss: "austerity" },
  { dev: "तेजः", iast: "tejaḥ", pos: "Nom", vibhakti: "Nom", sem: "ELEMENT_LOC", gloss: "radiance" },
  { dev: "विद्या", iast: "vidyā", pos: "Nom", vibhakti: "Nom", sem: "ABSTRACT", gloss: "wisdom" },
  { dev: "कृपा", iast: "kṛpā", pos: "Nom", vibhakti: "Nom", sem: "ABSTRACT", gloss: "divine grace" },
  { dev: "शान्तिः", iast: "śāntiḥ", pos: "Nom", vibhakti: "Nom", sem: "ABSTRACT", gloss: "peace" },
  { dev: "शक्तिः", iast: "śaktiḥ", pos: "Nom", vibhakti: "Nom", sem: "ABSTRACT", gloss: "sacred energy" },
  { dev: "भक्तिः", iast: "bhaktiḥ", pos: "Nom", vibhakti: "Nom", sem: "ABSTRACT", gloss: "devotion" },
  { dev: "बुद्धिः", iast: "buddhiḥ", pos: "Nom", vibhakti: "Nom", sem: "ABSTRACT", gloss: "awakened intellect" },
  { dev: "सिद्धिः", iast: "siddhiḥ", pos: "Nom", vibhakti: "Nom", sem: "ABSTRACT", gloss: "mastery" },
  { dev: "आनन्दः", iast: "Ānandaḥ", pos: "Nom", vibhakti: "Nom", sem: "ABSTRACT", gloss: "supreme bliss" },
  { dev: "प्रकाशः", iast: "Prakāśaḥ", pos: "Nom", vibhakti: "Nom", sem: "ELEMENT_LOC", gloss: "illuminating light" },
  { dev: "शङ्करः", iast: "Śaṅkaraḥ", pos: "Nom", vibhakti: "Nom", sem: "ANIMATE", gloss: "Śaṅkara" },
  { dev: "माधवः", iast: "Mādhavaḥ", pos: "Nom", vibhakti: "Nom", sem: "ANIMATE", gloss: "Mādhava" },
  { dev: "केशवः", iast: "Keśavaḥ", pos: "Nom", vibhakti: "Nom", sem: "ANIMATE", gloss: "Keśava" },
  { dev: "गोविन्दः", iast: "Govindaḥ", pos: "Nom", vibhakti: "Nom", sem: "ANIMATE", gloss: "Govinda" },
  { dev: "ईश्वरः", iast: "Īśvaraḥ", pos: "Nom", vibhakti: "Nom", sem: "ANIMATE", gloss: "the Cosmic Sovereign" },
  { dev: "गायत्री", iast: "Gāyatrī", pos: "Nom", vibhakti: "Nom", sem: "SPEECH", gloss: "Gāyatrī" },
  { dev: "सरस्वती", iast: "Sarasvatī", pos: "Nom", vibhakti: "Nom", sem: "ANIMATE", gloss: "Sarasvatī" },
  { dev: "उमया", iast: "umayā", pos: "Obl", vibhakti: "Inst", sem: "ANIMATE", gloss: "along with Umā" },
  { dev: "रामेण", iast: "Rāmeṇa", pos: "Obl", vibhakti: "Inst", sem: "ANIMATE", gloss: "by Rāma" },
  { dev: "गुरवे", iast: "gurave", pos: "Obl", vibhakti: "Dat", sem: "ANIMATE", gloss: "unto the Guru" },
  { dev: "ऋषेः", iast: "ṛṣeḥ", pos: "Obl", vibhakti: "Gen", sem: "ANIMATE", gloss: "of the sage" },
  { dev: "नः", iast: "naḥ", pos: "Obl", vibhakti: "Gen", sem: "ANIMATE", gloss: "our" },
  { dev: "रामे", iast: "Rāme", pos: "Obl", vibhakti: "Loc", sem: "ANIMATE", gloss: "in Rāma" },
  { dev: "खे", iast: "khe", pos: "Obl", vibhakti: "Loc", sem: "ELEMENT_LOC", gloss: "in the sky" },
  { dev: "इह", iast: "iha", pos: "Obl", vibhakti: "Loc", sem: "ELEMENT_LOC", gloss: "here in this world" },
  { dev: "दिवि", iast: "divi", pos: "Obl", vibhakti: "Loc", sem: "ELEMENT_LOC", gloss: "in heaven" },
  { dev: "हृदि", iast: "hṛdi", pos: "Obl", vibhakti: "Loc", sem: "ABSTRACT", gloss: "in the heart" },
  { dev: "खम्", iast: "kham", pos: "Acc", vibhakti: "Acc", sem: "ELEMENT_LOC", gloss: "toward the infinite sky" },
  { dev: "ऋतम्", iast: "ṛtam", pos: "Acc", vibhakti: "Acc", sem: "ABSTRACT", gloss: "cosmic truth" },
  { dev: "अरिम्", iast: "arim", pos: "Acc", vibhakti: "Acc", sem: "ANIMATE", gloss: "the adversary" },
  { dev: "आर्याम्", iast: "āryām", pos: "Acc", vibhakti: "Acc", sem: "ANIMATE", gloss: "the noble lady" },
  { dev: "माम्", iast: "mām", pos: "Acc", vibhakti: "Acc", sem: "ANIMATE", gloss: "me" },
  { dev: "त्वाम्", iast: "tvām", pos: "Acc", vibhakti: "Acc", sem: "ANIMATE", gloss: "thee" },
  { dev: "तत्", iast: "tat", pos: "Acc", vibhakti: "Acc", sem: "ANY", gloss: "that truth" },
  { dev: "सुखम्", iast: "sukham", pos: "Acc", vibhakti: "Acc", sem: "ABSTRACT", gloss: "inner bliss" },
  { dev: "सत्यम्", iast: "satyam", pos: "Acc", vibhakti: "Acc", sem: "ABSTRACT", gloss: "eternal truth" },
  { dev: "रम्यम्", iast: "ramyam", pos: "Acc", vibhakti: "Acc", sem: "ABSTRACT", gloss: "harmony" },
  { dev: "ज्ञानम्", iast: "jñānam", pos: "Acc", vibhakti: "Acc", sem: "ABSTRACT", gloss: "transcendent knowledge" },
  { dev: "ध्यानम्", iast: "dhyānam", pos: "Acc", vibhakti: "Acc", sem: "ABSTRACT", gloss: "deep meditation" },
  { dev: "प्रेम", iast: "prema", pos: "Acc", vibhakti: "Acc", sem: "ABSTRACT", gloss: "unconditional love" },
  { dev: "मोक्षम्", iast: "mokṣam", pos: "Acc", vibhakti: "Acc", sem: "ABSTRACT", gloss: "liberation" },
  { dev: "धर्मम्", iast: "dharmam", pos: "Acc", vibhakti: "Acc", sem: "ABSTRACT", gloss: "righteousness" },
  { dev: "वेदम्", iast: "vedam", pos: "Acc", vibhakti: "Acc", sem: "SPEECH", gloss: "the Veda" },
  { dev: "लोकम्", iast: "lokam", pos: "Acc", vibhakti: "Acc", sem: "ELEMENT_LOC", gloss: "the world" },
  { dev: "अमृतम्", iast: "Amṛtam", pos: "Acc", vibhakti: "Acc", sem: "ABSTRACT", gloss: "nectar of immortality" },
  { dev: "कल्याणम्", iast: "Kalyāṇam", pos: "Acc", vibhakti: "Acc", sem: "ABSTRACT", gloss: "auspicious well-being" },
  { dev: "अक्षरम्", iast: "Akṣaram", pos: "Acc", vibhakti: "Acc", sem: "SPEECH", gloss: "imperishable syllable" },
  { dev: "हृदयम्", iast: "Hṛdayam", pos: "Acc", vibhakti: "Acc", sem: "ABSTRACT", gloss: "spiritual heart" },
  { dev: "भुवनम्", iast: "Bhuvanam", pos: "Acc", vibhakti: "Acc", sem: "ELEMENT_LOC", gloss: "the universe" },
  { dev: "यत्", iast: "yat", pos: "Rel", vibhakti: "Nom", sem: "ANY", gloss: "which" },
  { dev: "यः", iast: "yaḥ", pos: "Rel", vibhakti: "Nom", sem: "ANIMATE", gloss: "whoever" },
  { dev: "या", iast: "yā", pos: "Rel", vibhakti: "Nom", sem: "ANIMATE", gloss: "she who" },
  { dev: "कः", iast: "kaḥ", pos: "Int", vibhakti: "Nom", sem: "ANIMATE", gloss: "who" },
  { dev: "का", iast: "kā", pos: "Int", vibhakti: "Nom", sem: "ANY", gloss: "what" },
  { dev: "किम्", iast: "kim", pos: "Int", vibhakti: "Nom", sem: "ANY", gloss: "what" },
  { dev: "अनघः", iast: "anaghaḥ", pos: "Adj", vibhakti: "Nom", sem: "ANIMATE", gloss: "sinless" },
  { dev: "सुधीः", iast: "sudhīḥ", pos: "Adj", vibhakti: "Nom", sem: "ANIMATE", gloss: "wise" },
  { dev: "सत्यः", iast: "satyaḥ", pos: "Adj", vibhakti: "Nom", sem: "ANIMATE", gloss: "truthful" },
  { dev: "रम्यः", iast: "ramyaḥ", pos: "Adj", vibhakti: "Nom", sem: "ANY", gloss: "delightful" },
  { dev: "अमरः", iast: "amaraḥ", pos: "Adj", vibhakti: "Nom", sem: "ANIMATE", gloss: "immortal" },
  { dev: "अमलः", iast: "amalaḥ", pos: "Adj", vibhakti: "Nom", sem: "ANY", gloss: "spotless" },
  { dev: "अभयः", iast: "abhayaḥ", pos: "Adj", vibhakti: "Nom", sem: "ANIMATE", gloss: "fearless" },
  { dev: "तपकः", iast: "tapakaḥ", pos: "Adj", vibhakti: "Nom", sem: "ANIMATE", gloss: "radiant" },
  { dev: "नित्यः", iast: "nityaḥ", pos: "Adj", vibhakti: "Nom", sem: "ANY", gloss: "eternal" },
  { dev: "शुद्धः", iast: "śuddhaḥ", pos: "Adj", vibhakti: "Nom", sem: "ANY", gloss: "pure" },
  { dev: "धीरः", iast: "dhīraḥ", pos: "Adj", vibhakti: "Nom", sem: "ANIMATE", gloss: "steadfast" },
  { dev: "वीरः", iast: "vīraḥ", pos: "Adj", vibhakti: "Nom", sem: "ANIMATE", gloss: "heroic" },
  { dev: "धन्यः", iast: "dhanyaḥ", pos: "Adj", vibhakti: "Nom", sem: "ANIMATE", gloss: "blessed" },
  { dev: "च", iast: "ca", pos: "Conj", vibhakti: "Ind", sem: "ANY", gloss: "and" },
  { dev: "वा", iast: "vā", pos: "Conj", vibhakti: "Ind", sem: "ANY", gloss: "or" },
  { dev: "अपि", iast: "api", pos: "Part", vibhakti: "Ind", sem: "ANY", gloss: "indeed" },
  { dev: "नु", iast: "nu", pos: "Part", vibhakti: "Ind", sem: "ANY", gloss: "truly" },
  { dev: "एव", iast: "eva", pos: "Part", vibhakti: "Ind", sem: "ANY", gloss: "verily" },
  { dev: "किल", iast: "kila", pos: "Part", vibhakti: "Ind", sem: "ANY", gloss: "indeed" },
  { dev: "सदा", iast: "sadā", pos: "Ind", vibhakti: "Ind", sem: "ANY", gloss: "always" },
  { dev: "तथा", iast: "tathā", pos: "Ind", vibhakti: "Ind", sem: "ANY", gloss: "thus" },
  { dev: "यथा", iast: "yathā", pos: "Ind", vibhakti: "Ind", sem: "ANY", gloss: "just as" },
  { dev: "न", iast: "na", pos: "Neg", vibhakti: "Ind", sem: "ANY", gloss: "not" },
  { dev: "मा", iast: "mā", pos: "NegImp", vibhakti: "Ind", sem: "ANY", gloss: "do not" },
  { dev: "पपौ", iast: "papau", pos: "Verb", vibhakti: "Verb_3sg", num: "sg", valency: "intrans", subj_sem: ["ANIMATE"], obj_sem: ["ELEMENT_LOC", "ABSTRACT"], gloss: "drank" },
  { dev: "ययौ", iast: "yayau", pos: "Verb", vibhakti: "Verb_3sg", num: "sg", valency: "intrans", subj_sem: ["ANIMATE"], obj_sem: ["ELEMENT_LOC"], gloss: "went" },
  { dev: "इयाय", iast: "iyāya", pos: "Verb", vibhakti: "Verb_3sg", num: "sg", valency: "trans", subj_sem: ["ANIMATE"], obj_sem: ["ELEMENT_LOC", "ANIMATE"], gloss: "approached" },
  { dev: "ईयतुः", iast: "īyatuḥ", pos: "Verb", vibhakti: "Verb_3du", num: "du", valency: "trans", subj_sem: ["ANIMATE"], obj_sem: ["ELEMENT_LOC", "ANIMATE"], gloss: "both approached" },
  { dev: "रक्षति", iast: "rakṣati", pos: "Verb", vibhakti: "Verb_3sg", num: "sg", valency: "trans", subj_sem: ["ANIMATE"], obj_sem: ["ABSTRACT", "ANIMATE", "ELEMENT_LOC", "SPEECH"], gloss: "protects" },
  { dev: "नयति", iast: "nayati", pos: "Verb", vibhakti: "Verb_3sg", num: "sg", valency: "trans", subj_sem: ["ANIMATE"], obj_sem: ["ANIMATE", "ELEMENT_LOC", "ABSTRACT"], gloss: "leads" },
  { dev: "यजति", iast: "yajati", pos: "Verb", vibhakti: "Verb_3sg", num: "sg", valency: "trans", subj_sem: ["ANIMATE"], obj_sem: ["ANIMATE", "ELEMENT_LOC"], gloss: "worships" },
  { dev: "वदति", iast: "vadati", pos: "Verb", vibhakti: "Verb_3sg", num: "sg", valency: "trans", subj_sem: ["ANIMATE", "SPEECH"], obj_sem: ["SPEECH", "ABSTRACT"], gloss: "proclaims" },
  { dev: "पठति", iast: "paṭhati", pos: "Verb", vibhakti: "Verb_3sg", num: "sg", valency: "trans", subj_sem: ["ANIMATE"], obj_sem: ["SPEECH", "ABSTRACT"], gloss: "recites" },
  { dev: "भजति", iast: "bhajati", pos: "Verb", vibhakti: "Verb_3sg", num: "sg", valency: "trans", subj_sem: ["ANIMATE"], obj_sem: ["ANIMATE", "ABSTRACT"], gloss: "adores" },
  { dev: "जयति", iast: "jayati", pos: "Verb", vibhakti: "Verb_3sg", num: "sg", valency: "trans", subj_sem: ["ANIMATE", "ABSTRACT"], obj_sem: ["ANIMATE", "ELEMENT_LOC"], gloss: "conquers" },
  { dev: "पश्यति", iast: "paśyati", pos: "Verb", vibhakti: "Verb_3sg", num: "sg", valency: "trans", subj_sem: ["ANIMATE"], obj_sem: ["ANIMATE", "ABSTRACT", "ELEMENT_LOC", "SPEECH"], gloss: "beholds" },
  { dev: "शृणोति", iast: "śṛṇoti", pos: "Verb", vibhakti: "Verb_3sg", num: "sg", valency: "trans", subj_sem: ["ANIMATE"], obj_sem: ["SPEECH", "ABSTRACT"], gloss: "listens to" },
  { dev: "जानाति", iast: "jānāti", pos: "Verb", vibhakti: "Verb_3sg", num: "sg", valency: "trans", subj_sem: ["ANIMATE"], obj_sem: ["ABSTRACT", "SPEECH", "ANIMATE"], gloss: "knows" },
  { dev: "गच्छति", iast: "gacchati", pos: "Verb", vibhakti: "Verb_3sg", num: "sg", valency: "trans", subj_sem: ["ANIMATE"], obj_sem: ["ELEMENT_LOC", "ABSTRACT", "ANIMATE"], gloss: "attains" },
  { dev: "ददाति", iast: "dadāti", pos: "Verb", vibhakti: "Verb_3sg", num: "sg", valency: "trans", subj_sem: ["ANIMATE"], obj_sem: ["ABSTRACT", "SPEECH"], gloss: "bestows" },
  { dev: "हरति", iast: "harati", pos: "Verb", vibhakti: "Verb_3sg", num: "sg", valency: "trans", subj_sem: ["ANIMATE", "ABSTRACT"], obj_sem: ["ANIMATE", "ABSTRACT"], gloss: "dispels" },
  { dev: "रमति", iast: "ramati", pos: "Verb", vibhakti: "Verb_3sg", num: "sg", valency: "intrans", subj_sem: ["ANIMATE"], obj_sem: [], gloss: "rejoices" },
  { dev: "तपति", iast: "tapati", pos: "Verb", vibhakti: "Verb_3sg", num: "sg", valency: "intrans", subj_sem: ["ANIMATE", "ELEMENT_LOC"], obj_sem: [], gloss: "shines" },
  { dev: "भवति", iast: "bhavati", pos: "Verb", vibhakti: "Verb_3sg", num: "sg", valency: "intrans", subj_sem: ["ANIMATE", "ABSTRACT", "ELEMENT_LOC", "SPEECH"], obj_sem: [], gloss: "becomes" },
  { dev: "चरति", iast: "carati", pos: "Verb", vibhakti: "Verb_3sg", num: "sg", valency: "intrans", subj_sem: ["ANIMATE"], obj_sem: [], gloss: "walks in dharma" },
  { dev: "राजते", iast: "rājate", pos: "Verb", vibhakti: "Verb_3sg", num: "sg", valency: "intrans", subj_sem: ["ANIMATE", "ABSTRACT", "ELEMENT_LOC", "SPEECH"], obj_sem: [], gloss: "shines resplendently" }
];

const COLLOCATION_PMI_BONUSES = {
  "ऋषिः|ऋतम्": 5.5,
  "ऋतम्|रक्षति": 6.0,
  "ऋषिः|रक्षति": 5.0,
  "अरिम्|नयति": 5.0,
  "खम्|नयति": 4.5,
  "आर्याम्|इयाय": 6.0,
  "उमया|ऋषेः": 6.0,
  "ऋषेः|आर्याम्": 6.0,
  "गौः|ईशः": 5.5,
  "उमा|धीः": 6.0,
  "धीः|सुधीः": 5.5,
  "सत्यम्|जयति": 5.5,
  "रामः|च": 5.5,
  "कः|पपौ": 6.0
};

const IAST_LONG_VOWELS = new Set(["ā", "ī", "ū", "ṝ", "ḹ", "e", "o"]);
const IAST_ALL_VOWELS = new Set(["a", "i", "u", "ṛ", "ḷ", "ā", "ī", "ū", "ṝ", "ḹ", "e", "o"]);

function computeIastLaghuGuru(iastText) {
  const s = (iastText || "").toLowerCase().replace(/[^a-zāīūṛṝḷḹṅñṭḍṇśṣḥṁṃ]/g, "");
  const weights = [];
  let i = 0;
  const n = s.length;
  while (i < n) {
    const ch = s[i];
    if (IAST_ALL_VOWELS.has(ch)) {
      if (ch === "a" && i + 1 < n && (s[i + 1] === "i" || s[i + 1] === "u")) {
        weights.push("G");
        i += 2;
        continue;
      }
      if (IAST_LONG_VOWELS.has(ch)) {
        weights.push("G");
        i += 1;
        continue;
      }
      let j = i + 1;
      let consCount = 0;
      let hasAyogavaha = false;
      while (j < n && !IAST_ALL_VOWELS.has(s[j])) {
        if (s[j] === "ḥ" || s[j] === "ṁ" || s[j] === "ṃ") {
          hasAyogavaha = true;
        } else {
          consCount++;
        }
        j++;
      }
      weights.push((hasAyogavaha || consCount >= 2) ? "G" : "L");
      i++;
    } else {
      i++;
    }
  }
  return weights;
}

function scoreAnushtubhCadence(prevSylCount, wordWeights) {
  if (!wordWeights || !wordWeights.length) return 0.0;
  let score = 0.0;
  for (let offset = 0; offset < wordWeights.length; offset++) {
    const w = wordWeights[offset];
    const absIdx = prevSylCount + offset;
    const padaNum = Math.floor(absIdx / 8);
    const posInPada = absIdx % 8;
    const isEvenPada = (padaNum % 2 === 1);

    if (posInPada === 4) {
      score += w === "L" ? 1.8 : -1.2;
    } else if (posInPada === 5) {
      score += w === "G" ? 2.0 : -1.5;
    } else if (posInPada === 6) {
      const expected = isEvenPada ? "L" : "G";
      score += w === expected ? 2.2 : -1.5;
    } else if (posInPada === 7) {
      score += w === "G" ? 1.2 : 0.0;
    }
  }
  return score;
}

let LEXICON_INDEX = null;
function getLexiconIndex() {
  if (LEXICON_INDEX) return LEXICON_INDEX;
  LEXICON_INDEX = {};
  SANSKRIT_MORPHOLOGICAL_LEXICON.forEach(entry => {
    const decoded = decodeKatapayadi(entry.dev);
    const fwdDigits = decoded.digits.join("");
    if (fwdDigits) {
      const enriched = Object.assign({}, entry, {
        lg: computeIastLaghuGuru(entry.iast),
        subj_sem: new Set(entry.subj_sem || []),
        obj_sem: new Set(entry.obj_sem || [])
      });
      if (!LEXICON_INDEX[fwdDigits]) LEXICON_INDEX[fwdDigits] = [];
      LEXICON_INDEX[fwdDigits].push(enriched);
    }
  });
  return LEXICON_INDEX;
}

function inflectEnglishNegatedVerb(verbGloss, negType) {
  const v = (verbGloss || "").trim();
  if (negType === "NegImp") {
    return `do not ${v}`;
  }
  const pastToBase = {
    "drank": "did not drink",
    "went": "did not go",
    "approached": "did not approach",
    "both approached": "both did not approach"
  };
  if (pastToBase[v]) return pastToBase[v];
  if (v.endsWith("es") && v.length > 3) return `does not ${v.slice(0, -2)}`;
  if (v.endsWith("s") && !v.endsWith("ss") && v.length > 2) return `does not ${v.slice(0, -1)}`;
  return `does not ${v}`;
}

function translateClauseToEnglishSVO(clause, punctLat) {
  const vocatives = [];
  const leadConjs = [];
  const subjects = [];
  let pendingAdjs = [];
  const objects = [];
  const genitives = [];
  const obliques = [];
  const adverbs = [];
  const particles = [];
  const verbs = [];
  let negType = null;

  clause.forEach((w, idx) => {
    const pos = w.pos;
    const vib = w.vibhakti || pos;
    const gloss = (w.gloss || "").trim();

    if (pos === "Voc") {
      vocatives.push(`${gloss}!`);
    } else if (pos === "Conj") {
      if (idx === 0) {
        leadConjs.push(gloss);
      } else if (subjects.length) {
        subjects.push(gloss);
      } else {
        leadConjs.push(gloss);
      }
    } else if (pos === "Adj") {
      if (subjects.length && !verbs.length && subjects.length === 1) {
        subjects[subjects.length - 1] = `${gloss} ${subjects[subjects.length - 1]}`;
      } else {
        pendingAdjs.push(gloss);
      }
    } else if (["Nom", "Int", "Rel"].includes(pos)) {
      const nounPhrase = pendingAdjs.length ? `${pendingAdjs.join(" ")} ${gloss}` : gloss;
      pendingAdjs = [];
      subjects.push(nounPhrase);
    } else if (pos === "Acc") {
      const objPhrase = pendingAdjs.length ? `${pendingAdjs.join(" ")} ${gloss}` : gloss;
      pendingAdjs = [];
      objects.push(objPhrase);
    } else if (pos === "Obl") {
      if (vib === "Gen") {
        genitives.push(gloss);
      } else {
        obliques.push(gloss);
      }
    } else if (pos === "Neg" || pos === "NegImp") {
      negType = pos;
    } else if (pos === "Verb") {
      verbs.push(gloss);
    } else if (pos === "Ind") {
      adverbs.push(gloss);
    } else if (pos === "Part") {
      particles.push(gloss);
    }
  });

  if (genitives.length) {
    const genStr = genitives.join(" ");
    if (objects.length) {
      if (genStr === "our") {
        objects[0] = `our ${objects[0]}`;
      } else {
        objects[objects.length - 1] = `${objects[objects.length - 1]} ${genStr}`;
      }
    } else if (subjects.length) {
      if (genStr === "our") {
        subjects[0] = `our ${subjects[0]}`;
      } else {
        subjects[subjects.length - 1] = `${subjects[subjects.length - 1]} ${genStr}`;
      }
    } else {
      obliques.unshift(genStr);
    }
  }

  const predAdjs = pendingAdjs;
  const svoTokens = [];
  if (vocatives.length) svoTokens.push(...vocatives);
  if (leadConjs.length) svoTokens.push(...leadConjs);
  if (particles.length && !verbs.length && subjects.length <= 1) {
    svoTokens.push(...particles);
  }

  if (verbs.length) {
    if (subjects.length) svoTokens.push(...subjects);
    if (adverbs.length) svoTokens.push(...adverbs);
    if (particles.length && subjects.length) svoTokens.push(...particles);

    let verbPhrase = verbs.join(" ");
    if (negType) {
      verbPhrase = inflectEnglishNegatedVerb(verbPhrase, negType);
    }
    svoTokens.push(verbPhrase);

    if (objects.length) svoTokens.push(...objects);
    if (predAdjs.length) svoTokens.push(...predAdjs);
    if (obliques.length) svoTokens.push(...obliques);
  } else {
    if (subjects.length >= 2) {
      const subjPart = subjects[0];
      const predPart = subjects.slice(1).join(" ");
      const copula = subjPart.includes("and") ? "are" : "is";
      svoTokens.push(subjPart);
      if (particles.length) svoTokens.push(...particles);
      svoTokens.push(copula);
      if (negType) svoTokens.push("not");
      svoTokens.push(predPart);
    } else {
      if (subjects.length) svoTokens.push(...subjects);
      if (predAdjs.length) {
        if (subjects.length) {
          svoTokens.push("is");
          if (negType) svoTokens.push("not");
        }
        svoTokens.push(...predAdjs);
      }
      if (objects.length) svoTokens.push(...objects);
      if (obliques.length) svoTokens.push(...obliques);
      if (adverbs.length) svoTokens.push(...adverbs);
      if (particles.length && subjects.length > 1) svoTokens.push(...particles);
    }
  }

  let sentence = svoTokens.filter(Boolean).join(" ").trim();
  if (!sentence) return "";
  sentence = sentence[0].toUpperCase() + sentence.slice(1);
  if (!/[?!.]$/.test(sentence)) sentence += punctLat;
  return sentence;
}

function formatValencyAndChandasVerse(words) {
  if (words.length === 1 && words[0].pos === "Sutra") {
    let dev = words[0].dev;
    if ((dev.includes("कः") || dev.includes("किम्") || dev.includes("का")) && !dev.endsWith("?")) dev += "?";
    return {
      devanagari: dev,
      iast: words[0].iast,
      pos_breakdown: `${words[0].iast} [Praśna-Alaṅkāra / Sūtra]`,
      meaning: words[0].gloss,
      type: "Anuṣṭubh / Rhetorical Verse"
    };
  }

  const clauses = [];
  let curClause = [];
  let kartaCount = 0;
  let hasKarma = false;

  for (let idx = 0; idx < words.length; idx++) {
    const w = words[idx];
    curClause.push(w);
    const pos = w.pos;
    if (["Nom", "Rel", "Int"].includes(pos)) kartaCount++;
    else if (pos === "Acc") hasKarma = true;

    const isLast = (idx === words.length - 1);
    const nxtPos = !isLast ? words[idx + 1].pos : "";
    let shouldClose = false;

    if (isLast) {
      shouldClose = true;
    } else if (pos === "Verb") {
      if (!["Part", "Ind"].includes(nxtPos)) shouldClose = true;
    } else if (["Part", "Ind"].includes(pos) && curClause.some(x => x.pos === "Verb")) {
      shouldClose = true;
    } else if (kartaCount >= 1 && !hasKarma && curClause.length >= 2 && ["Adj", "Nom", "Int", "Part"].includes(pos)) {
      if (["Nom", "Voc", "Rel"].includes(nxtPos)) shouldClose = true;
    }

    if (shouldClose) {
      clauses.push(curClause);
      curClause = [];
      kartaCount = 0;
      hasKarma = false;
    }
  }

  const devParts = [];
  const iastParts = [];
  const engParts = [];

  clauses.forEach((clause, cIdx) => {
    const hasInt = clause.some(w => w.pos === "Int");
    const hasVoc = clause.some(w => w.pos === "Voc");
    const isFinalEven = (cIdx === clauses.length - 1 && clauses.length >= 2);
    const punctDev = hasInt ? "?" : ((hasVoc && clause.length <= 2) ? "!" : (isFinalEven ? "॥" : "।"));
    const punctLat = hasInt ? "?" : ((hasVoc && clause.length <= 2) ? "!" : ".");

    const cDev = clause.map(w => w.dev).join(" ") + punctDev;
    const cIast = clause.map(w => w.iast).join(" ") + punctLat;
    const cEng = translateClauseToEnglishSVO(clause, punctLat);

    devParts.push(cDev);
    iastParts.push(cIast);
    if (cEng) engParts.push(cEng);
  });

  const posBreakdown = words.map(w => `${w.iast} [${w.vibhakti || w.pos}:${w.sem}]`).join(" + ");
  const verseType = clauses.length >= 2 ? "Anuṣṭubh Kāraka Verse" : "Yogyatā Sanskrit Verse";

  return {
    devanagari: devParts.join(" "),
    iast: iastParts.join(" "),
    pos_breakdown: posBreakdown,
    meaning: engParts.join(" "),
    type: verseType
  };
}

function beamSearchLocalVerses(forwardStr, targetStr, lexIndex, currentTopInput) {
  const n = forwardStr.length;
  const dp = Array.from({ length: n + 1 }, () => []);
  dp[0] = [{
    score: 0,
    words: [],
    usedCounts: {},
    sylCount: 0,
    kartaCount: 0,
    kartaNum: "sg",
    kartaSem: null,
    karmaSem: null,
    isCopularClosed: false,
    expCorr: false,
    clauseVibs: []
  }];

  for (let i = 0; i < n; i++) {
    if (!dp[i].length) continue;
    dp[i].sort((a, b) => b.score - a.score);
    dp[i] = dp[i].slice(0, 16);

    for (const st of dp[i]) {
      const prevWord = st.words.length ? st.words[st.words.length - 1] : null;
      const prevPos = prevWord ? prevWord.pos : "START";
      const maxSpan = Math.min(14, n - i);
      let matchedAny = false;

      for (let span = maxSpan; span >= 1; span--) {
        const chunk = forwardStr.slice(i, i + span);
        if (lexIndex[chunk]) {
          matchedAny = true;
          const candidates = lexIndex[chunk]
            .slice()
            .sort((a, b) => (st.usedCounts[a.dev] || 0) - (st.usedCounts[b.dev] || 0))
            .slice(0, 8);

          for (const cand of candidates) {
            const pos = cand.pos;
            const sem = cand.sem;
            const vib = cand.vibhakti || pos;

            if (prevPos === "Neg" && !["Verb", "Adj"].includes(pos)) continue;
            if (prevPos === "NegImp" && pos !== "Verb") continue;
            if (["Neg", "NegImp"].includes(pos) && i + span === n) continue;
            if (pos === "Conj" && (st.kartaCount === 0 || st.isCopularClosed || i + span === n)) continue;

            let nextKartaCount = st.kartaCount;
            let nextKartaNum = st.kartaNum;
            let nextKartaSem = st.kartaSem;
            let nextKarmaSem = st.karmaSem;
            let nextCopularClosed = st.isCopularClosed;
            let nextCorr = st.expCorr;
            let nextVibs = [...st.clauseVibs, vib];

            if (["Nom", "Int", "Rel"].includes(pos)) {
              if (st.kartaCount === 0) {
                nextKartaCount = 1;
                nextKartaNum = "sg";
                nextKartaSem = sem;
                if (pos === "Rel") {
                  nextCorr = true;
                } else if (st.expCorr && ["सः", "सा", "तत्"].includes(cand.dev)) {
                  nextCorr = false;
                }
              } else if (prevPos === "Conj") {
                nextKartaCount = st.kartaCount + 1;
                nextKartaNum = nextKartaCount === 2 ? "du" : "pl";
              } else if (st.kartaCount === 1 && st.karmaSem === null && !st.isCopularClosed && ["Nom", "Int"].includes(pos)) {
                nextCopularClosed = true;
              } else {
                continue;
              }
            }

            if (st.isCopularClosed && ["Acc", "Verb", "Obl"].includes(pos)) continue;

            const priorUses = st.usedCounts[cand.dev] || 0;
            const repPenalty = priorUses > 0 ? (-15.0 * Math.pow(priorUses, 1.7)) : 2.5;

            let diversityPenalty = 0.0;
            if (nextVibs.length >= 3) {
              const caseTokens = nextVibs.filter(v => !["Ind", "Verb_3sg", "Verb_3du"].includes(v));
              if (caseTokens.length >= 2) {
                const freq = {};
                let maxSame = 0;
                caseTokens.forEach(v => {
                  freq[v] = (freq[v] || 0) + 1;
                  if (freq[v] > maxSame) maxSame = freq[v];
                });
                if (maxSame / caseTokens.length > 0.5) {
                  diversityPenalty -= 14.0;
                }
              }
            }

            let yogyataScore = 0.0;
            if (pos === "Sutra") {
              yogyataScore += 14.0;
              nextVibs = [];
            } else if (["Nom", "Int", "Rel"].includes(pos)) {
              yogyataScore += st.kartaCount === 0 ? 5.5 : 4.5;
              if (st.expCorr && ["सः", "सा", "तत्"].includes(cand.dev)) yogyataScore += 8.5;
            } else if (pos === "Obl") {
              yogyataScore += 6.2;
            } else if (pos === "Acc") {
              if (st.expCorr && cand.dev === "तत्") {
                nextCorr = false;
                yogyataScore += 8.5;
              }
              if (nextKarmaSem === null) {
                nextKarmaSem = sem;
                yogyataScore += 5.5;
              } else {
                continue;
              }
            } else if (pos === "Adj") {
              yogyataScore += (st.kartaSem && (sem === "ANY" || sem === st.kartaSem)) ? 5.5 : 2.0;
            } else if (pos === "Verb") {
              const verbNum = cand.num || "sg";
              if (st.kartaCount >= 2 && verbNum !== "du") {
                yogyataScore -= 18.0;
              } else if (st.kartaCount <= 1 && verbNum === "du") {
                yogyataScore -= 18.0;
              } else {
                yogyataScore += 6.0;
              }

              const subjOk = (st.kartaSem === null || st.kartaSem === "ANY" || cand.subj_sem.has(st.kartaSem));
              yogyataScore += subjOk ? 6.0 : -22.0;

              if (cand.valency === "trans") {
                if (st.karmaSem === null) {
                  yogyataScore -= 9.0;
                } else if (st.karmaSem === "ANY" || cand.obj_sem.has(st.karmaSem)) {
                  yogyataScore += 9.0;
                } else {
                  yogyataScore -= 22.0;
                }
              } else {
                yogyataScore += st.karmaSem === null ? 7.0 : -5.0;
              }

              nextKartaCount = 0;
              nextKartaNum = "sg";
              nextKartaSem = null;
              nextKarmaSem = null;
              nextCopularClosed = false;
              nextVibs = [];
            } else if (["Part", "Conj", "Ind"].includes(pos)) {
              yogyataScore += ["Part", "Conj", "Neg", "NegImp"].includes(prevPos) ? -10.0 : 3.2;
              if (st.isCopularClosed && pos === "Part") {
                nextKartaCount = 0;
                nextKartaNum = "sg";
                nextKartaSem = null;
                nextCopularClosed = false;
                nextVibs = [];
              }
            }

            if (prevWord) {
              yogyataScore += (COLLOCATION_PMI_BONUSES[`${prevWord.dev}|${cand.dev}`] || 0.0);
            }

            const chandasScore = scoreAnushtubhCadence(st.sylCount, cand.lg);
            const nextSylCount = st.sylCount + cand.lg.length;
            const spanBonus = Math.pow(chunk.length, 1.55) * 2.6;

            const nextCounts = Object.assign({}, st.usedCounts);
            nextCounts[cand.dev] = priorUses + 1;

            dp[i + span].push({
              score: st.score + yogyataScore + chandasScore + spanBonus + repPenalty + diversityPenalty,
              words: [...st.words, cand],
              usedCounts: nextCounts,
              sylCount: nextSylCount,
              kartaCount: nextKartaCount,
              kartaNum: nextKartaNum,
              kartaSem: nextKartaSem,
              karmaSem: nextKarmaSem,
              isCopularClosed: nextCopularClosed,
              expCorr: nextCorr,
              clauseVibs: nextVibs
            });
          }
        }
      }

      if (!matchedAny) {
        const d = forwardStr[i];
        const choices = DIGIT_CONSONANT_CHOICES[d] || ["क (ka)"];
        const ch = choices[0].split(" ")[0];
        dp[i + 1].push({
          score: st.score - 3.0,
          words: [...st.words, { dev: ch, iast: ch, pos: "Part", vibhakti: "Ind", num: "sg", sem: "ANY", lg: ["L"], gloss: `syllable (${d})` }],
          usedCounts: st.usedCounts,
          sylCount: st.sylCount + 1,
          kartaCount: st.kartaCount,
          kartaNum: st.kartaNum,
          kartaSem: st.kartaSem,
          karmaSem: st.karmaSem,
          isCopularClosed: st.isCopularClosed,
          expCorr: st.expCorr,
          clauseVibs: st.clauseVibs
        });
      }
    }
  }

  const finalStates = dp[n]
    .map(st => ({ score: st.score - (st.expCorr ? 8.0 : 0.0), words: st.words }))
    .sort((a, b) => b.score - a.score);

  const out = [];
  for (const st of finalStates) {
    const formatted = formatValencyAndChandasVerse(st.words);
    if (formatted.devanagari === currentTopInput || out.some(x => x.devanagari === formatted.devanagari)) continue;

    const checkRev = decodeKatapayadi(formatted.devanagari).reversedStr;
    const digitsPreserved = (checkRev === targetStr);

    out.push({
      ...formatted,
      digits_preserved: digitsPreserved,
      verification: digitsPreserved ? "Pāṇinian Kāraka & Chandas • Exact Digits ✓" : "Pāṇinian Kāraka & Chandas"
    });
    if (out.length >= 4) break;
  }
  return out;
}

let currentVerifiedSentences = [];

function renderReverseSuggestionCards(items) {
  currentVerifiedSentences = items || [];
  const sugEl = document.getElementById("lexicalSuggestions");
  if (!sugEl) return;
  sugEl.innerHTML = "";
  items.slice(0, 4).forEach((item, i) => {
    const card = document.createElement("div");
    card.className = "lex-card" + (i === 0 ? " selected" : "");
    const isVerified = (item.verification || "").includes("✓");
    card.innerHTML = `
      <div>
        <div class="lex-dev">${item.devanagari}</div>
        <span class="lex-iast">(${item.iast})</span>
        <div class="lex-pos">${item.pos_breakdown || ""}</div>
        <div class="lex-meaning">${item.meaning}</div>
      </div>
      <div class="lex-badges-col">
        <span class="lex-badge ${isVerified ? "verified" : ""}">${item.verification || "Exact Digits ✓"}</span>
        <span class="lex-badge">${item.type || "Anuṣṭubh Kāraka Verse"}</span>
      </div>
    `;
    card.onclick = () => {
      document.querySelectorAll(".lex-card").forEach(c => c.classList.remove("selected"));
      card.classList.add("selected");
      document.getElementById("composedSanskritInput").value = item.devanagari;
      verifyComposedPreview();
    };
    sugEl.appendChild(card);
  });

  if (items.length > 0) {
    document.getElementById("composedSanskritInput").value = items[0].devanagari;
    verifyComposedPreview();
  }
  recordCurrentAnalysisToCSV();
}

let reverseFetchTimer = null;
function scheduleRemoteReverseFetch(targetStr, currentTopInput) {
  clearTimeout(reverseFetchTimer);
  const statusEl = document.getElementById("reverseEngineStatus");
  if (statusEl) statusEl.textContent = "Querying Inria & Kāraka Lock Solver...";

  reverseFetchTimer = setTimeout(async () => {
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 35000);
    try {
      const res = await fetch(`${API_BASE_URL}/api/reverse?target=${encodeURIComponent(targetStr)}`, {
        signal: controller.signal
      });
      clearTimeout(timeoutId);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      const remoteItems = (data.meaningful_phrases || []).filter(p => p.devanagari !== currentTopInput);
      if (remoteItems.length > 0) {
        renderReverseSuggestionCards(remoteItems);
        if (statusEl) statusEl.textContent = remoteItems[0].verification || "Inria & Kāraka Lock Verified";
      } else if (statusEl) {
        statusEl.textContent = "Strict Kartā & SVO Solver Active";
      }
    } catch (err) {
      clearTimeout(timeoutId);
      if (statusEl) statusEl.textContent = "Local Kartā & SVO Solver Active";
    }
  }, 600);
}

function populateTargetRagaDropdown() {
  const sel = document.getElementById("targetRagaSelect");
  if (!sel) return;
  sel.innerHTML = "";
  MELAKARTAS.forEach((name, idx) => {
    const num = idx + 1;
    const opt = document.createElement("option");
    opt.value = String(num);
    opt.textContent = `#${num} — ${name}`;
    if (num === 52) opt.selected = true;
    sel.appendChild(opt);
  });
}

function syncTargetNumberFromRaga() {
  const val = document.getElementById("targetRagaSelect").value;
  document.getElementById("targetNumberInput").value = val;
  updateReverseGenerator();
}

function syncFromMainAnalyzer() {
  const mainVal = document.getElementById("nameInput").value.trim();
  const decoded = decodeKatapayadi(mainVal);
  document.getElementById("targetNumberInput").value = decoded.reversedStr;
  updateReverseGenerator();
}

function toggleReversePanel() {
  const body = document.getElementById("reverseBody");
  body.style.display = body.style.display === "none" ? "block" : "none";
}

function toggleSyllableSlots() {
  const drawer = document.getElementById("syllableBuilderDrawer");
  drawer.style.display = drawer.style.display === "none" ? "block" : "none";
}

function appendMatra(ch) {
  const box = document.getElementById("composedSanskritInput");
  box.value += ch;
  verifyComposedPreview();
}

function verifyComposedPreview() {
  const text = document.getElementById("composedSanskritInput").value.trim();
  const metaEl = document.getElementById("revPreviewMeta");
  if (!text) {
    metaEl.textContent = "";
    return;
  }
  const targetStr = (document.getElementById("targetNumberInput").value || "").replace(/\D/g, "");
  const decoded = decodeKatapayadi(text);
  const raga = getRagaDetails(decoded.ragaNum);
  const matchMark = targetStr && decoded.reversedStr === targetStr ? " (Exact Digit Match ✓)" : "";
  metaEl.innerHTML = `Verified Kaṭapayādi Output: <strong>${decoded.reversedStr}</strong>${matchMark} → Raga <strong>#${raga.number} ${raga.name}</strong>`;
}

function updateReverseGenerator() {
  try {
    const targetInputEl = document.getElementById("targetNumberInput");
    const raw = targetInputEl ? targetInputEl.value.replace(/\D/g, "") : "111652";
    const targetStr = raw || "111652";
    const bigVal = BigInt(targetStr);
    const ragaNum = Number(((bigVal - 1n) % 72n) + 1n);
    const ragaName = MELAKARTAS[ragaNum - 1] || "Ramapriya";

    const sel = document.getElementById("targetRagaSelect");
    if (sel && sel.value !== String(ragaNum)) sel.value = String(ragaNum);

    const forwardDigits = targetStr.split("").reverse();
    const forwardStr = forwardDigits.join("");
    const summaryEl = document.getElementById("reverseSummary");
    if (summaryEl) {
      summaryEl.innerHTML =
        `Target <strong>${targetStr}</strong> (Raga #${ragaNum} <em>${ragaName}</em>) reverses to forward syllable digits: <strong style="color:var(--gold);">${forwardDigits.join(" → ")}</strong>`;
    }

    const lexIndex = getLexiconIndex();
    const currentTopInput = (document.getElementById("nameInput").value || "").trim();
    const localVerses = beamSearchLocalVerses(forwardStr, targetStr, lexIndex, currentTopInput);
    renderReverseSuggestionCards(localVerses);
    scheduleRemoteReverseFetch(targetStr, currentTopInput);

    const slotsEl = document.getElementById("reverseSlots");
    if (slotsEl) {
      slotsEl.innerHTML = "";
      forwardDigits.slice(0, 12).forEach((d, idx) => {
        const card = document.createElement("div");
        card.className = "rev-slot-card";
        card.innerHTML = `<div class="rev-slot-head">Syllable ${idx + 1} • Digit ${d}</div>`;
        const group = document.createElement("div");
        group.className = "rev-chip-group";

        (DIGIT_CONSONANT_CHOICES[d] || []).forEach(label => {
          const btn = document.createElement("button");
          btn.type = "button";
          btn.className = "rev-chip";
          btn.textContent = label;
          btn.onclick = () => {
            const devChar = label.split(" ")[0];
            const box = document.getElementById("composedSanskritInput");
            box.value += devChar;
            verifyComposedPreview();
          };
          group.appendChild(btn);
        });

        card.appendChild(group);
        slotsEl.appendChild(card);
      });
    }
  } catch (e) {
    console.error("Reverse generator error:", e);
  }
}

function clearComposedWord() {
  document.getElementById("composedSanskritInput").value = "";
  document.getElementById("revPreviewMeta").textContent = "";
  document.querySelectorAll(".lex-card").forEach(c => c.classList.remove("selected"));
}

function applyComposedToAnalyzer() {
  const composed = document.getElementById("composedSanskritInput").value.trim();
  if (!composed) return;
  const mainInput = document.getElementById("nameInput");
  mainInput.value = composed;
  updateRagaDisplay(false);
  mainInput.scrollIntoView({ behavior: "smooth", block: "center" });
}

const LOCAL_CONSTANTS = {
  "Pi (π)": { oeis: "A000796", digits: "314159265358979323846264338327950288419716939937510" },
  "Euler's e": { oeis: "A001113", digits: "271828182845904523536028747135266249775724709369995" },
  "Golden Ratio (φ)": { oeis: "A001622", digits: "161803398874989484820458683436563811772030917980576" },
  "Feigenbaum δ": { oeis: "A006890", digits: "466920160910299067185320382046620161725818557747576" },
  "Feigenbaum α": { oeis: "A006891", digits: "250290787509589282228390287321821578638127137672714" },
  "Catalan G": { oeis: "A006752", digits: "091596559417721901505460351493238411077414937428167" },
  "√2": { oeis: "A002193", digits: "141421356237309504880168872420969807856967187537694" }
};

const LOCAL_SEQUENCES = [
  { name: "Fibonacci", oeis: "A000045", terms: new Set(["13","21","34","55","89","144","233","377","610","987","1597","2584","4181","6765","10946","17711","28657","46368","75025","121393","196418","317811"]) },
  { name: "Catalan Number", oeis: "A000108", terms: new Set(["14","42","132","429","1430","4862","16796","58786","208012","742900","2674440"]) },
  { name: "Mandelbrot Period-2ⁿ", oeis: "A000079", terms: new Set(["16","32","64","128","256","512","1024","2048","4096","8192","16384","32768","65536"]) }
];

let patternFetchTimer = null;
let currentPatternSummaryList = [];

function detectLocalPatterns(reversedStr) {
  const tags = [];
  for (const seq of LOCAL_SEQUENCES) {
    if (seq.terms.has(reversedStr)) {
      tags.push({ label: `${seq.name} (${seq.oeis})`, url: `https://oeis.org/${seq.oeis}` });
    }
  }
  if (reversedStr.length >= 2 && reversedStr === reversedStr.split("").reverse().join("")) {
    tags.push({ label: "Palindrome (A002113)", url: "https://oeis.org/A002113" });
  }
  for (const [cName, meta] of Object.entries(LOCAL_CONSTANTS)) {
    if (reversedStr.length >= 4 && reversedStr.length <= 16 && meta.digits.includes(reversedStr)) {
      tags.push({ label: `${cName} prefix/fragment (${meta.oeis})`, url: `https://oeis.org/${meta.oeis}` });
    } else if (reversedStr.length > 16) {
      for (let i = 0; i <= reversedStr.length - 5; i++) {
        const sub = reversedStr.slice(i, i + 5);
        const pos = meta.digits.indexOf(sub);
        if (pos !== -1) {
          tags.push({ label: `${cName} digits [${sub}] @ #${pos + 1} (${meta.oeis})`, url: `https://oeis.org/${meta.oeis}` });
          break;
        }
      }
    }
  }
  return tags;
}

function renderPatternTags(tags, summaryText) {
  currentPatternSummaryList = tags.map(t => t.label);
  const summaryEl = document.getElementById("patternSummary");
  const tagsEl = document.getElementById("patternTags");
  if (summaryEl) summaryEl.textContent = summaryText;
  if (!tagsEl) return;
  tagsEl.innerHTML = "";
  tags.forEach(t => {
    const a = document.createElement("a");
    a.className = "p-tag";
    a.href = t.url;
    a.target = "_blank";
    a.rel = "noopener noreferrer";
    a.textContent = t.label;
    tagsEl.appendChild(a);
  });
  recordCurrentAnalysisToCSV();
}

function scheduleRemotePatternLookup(inputText, localTags) {
  clearTimeout(patternFetchTimer);
  patternFetchTimer = setTimeout(async () => {
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 35000);

    try {
      const res = await fetch(`${API_BASE_URL}/api/pattern?q=${encodeURIComponent(inputText)}`, {
        signal: controller.signal
      });
      clearTimeout(timeoutId);

      if (!res.ok) {
        throw new Error(`HTTP ${res.status} from /api/pattern`);
      }

      const data = await res.json();
      const merged = [...localTags];
      const seen = new Set(merged.map(x => x.label));

      (data.exact_matches || []).forEach(m => {
        const lbl = `${m.name} (${m.oeis})`;
        if (!seen.has(lbl)) {
          seen.add(lbl);
          merged.push({ label: lbl, url: `https://oeis.org/${m.oeis}` });
        }
      });
      (data.properties || []).forEach(p => {
        const lbl = `${p.name} (${p.oeis})`;
        if (!seen.has(lbl)) {
          seen.add(lbl);
          merged.push({ label: lbl, url: `https://oeis.org/${p.oeis}` });
        }
      });
      (data.constant_substrings || []).forEach(c => {
        const lbl = `${c.constant} [${c.fragment}] @ digit #${c.digit_offset} (${c.oeis})`;
        if (!seen.has(lbl)) {
          seen.add(lbl);
          merged.push({ label: lbl, url: `https://oeis.org/${c.oeis}` });
        }
      });
      (data.oeis_results || []).forEach(o => {
        const shortName = o.name.length > 48 ? `${o.name.slice(0, 48)}...` : o.name;
        const lbl = `OEIS ${o.id}: ${shortName}`;
        if (!seen.has(lbl)) {
          seen.add(lbl);
          merged.push({ label: lbl, url: o.url });
        }
      });

      if (merged.length > 0) {
        renderPatternTags(merged, `Matched ${merged.length} mathematical / OEIS pattern(s) across ${data.digit_count} digits:`);
      } else {
        renderPatternTags(
          [{ label: `Search "${data.reversed_digits.slice(0, 12)}" on OEIS ↗`, url: `https://oeis.org/search?q=${data.reversed_digits.slice(0, 12)}` }],
          `Unique ${data.digit_count}-digit Katapayadi sequence (no exact constant prefix match).`
        );
      }
    } catch (err) {
      clearTimeout(timeoutId);
      const fallbackDigits = decodeKatapayadi(inputText).reversedStr.slice(0, 12);
      renderPatternTags(
        [...localTags, { label: `Search "${fallbackDigits}" directly on OEIS ↗`, url: `https://oeis.org/search?q=${fallbackDigits}` }],
        `Backend pattern lookup unavailable (${err.name === "AbortError" ? "Render cold-start timeout" : err.message}). Showing local matches:`
      );
    }
  }, 650);
}

const RESEARCH_LOG_KEY = "katapayadi_research_csv_logs_v1";

function loadResearchLogs() {
  try {
    return JSON.parse(localStorage.getItem(RESEARCH_LOG_KEY)) || [];
  } catch {
    return [];
  }
}

function saveResearchLogs(logs) {
  localStorage.setItem(RESEARCH_LOG_KEY, JSON.stringify(logs));
  const btn = document.getElementById("exportCsvBtn");
  if (btn) {
    btn.textContent = `Download Research CSV (${logs.length} ${logs.length === 1 ? "Row" : "Rows"})`;
  }
}

function recordCurrentAnalysisToCSV() {
  try {
    const inputStr = (document.getElementById("nameInput").value || "").trim();
    if (!inputStr) return;

    const { ragaNum, rawNum, reversedStr } = decodeKatapayadi(inputStr);
    const info = getRagaDetails(ragaNum);
    const sonic = computePersonalSonicShruti(ragaNum, rawNum);

    const patternStr = currentPatternSummaryList
      .filter(x => !x.startsWith("Search "))
      .join("; ") || "None";

    const verifiedSentencesStr = currentVerifiedSentences
      .slice(0, 2)
      .map(s => `${s.devanagari} (${s.iast}) — ${s.meaning}`)
      .join(" | ") || "N/A";

    const logs = loadResearchLogs();
    const existingIdx = logs.findIndex(r => r.input === inputStr);
    const record = {
      input: inputStr,
      personalShrutiHz: sonic.tonicHz,
      ragaNumber: info.number,
      ragaName: info.name,
      katapayadiValue: reversedStr,
      mathPatterns: patternStr,
      verifiedSentences: verifiedSentencesStr
    };

    if (existingIdx !== -1) {
      logs[existingIdx] = record;
    } else {
      logs.push(record);
    }
    saveResearchLogs(logs);
  } catch (e) {
    console.error("CSV logging error:", e);
  }
}

function escapeCSVField(val) {
  const str = String(val ?? "");
  if (/[",\n\r]/.test(str)) {
    return `"${str.replace(/"/g, '""')}"`;
  }
  return str;
}

function downloadResearchCSV() {
  recordCurrentAnalysisToCSV();
  const logs = loadResearchLogs();
  if (!logs.length) {
    alert("No analysis rows logged yet. Enter a name, number, or verse first.");
    return;
  }

  const headers = [
    "S. No.",
    "Input String",
    "Personal Sonic Shruti (Hz)",
    "Melakarta Raga #",
    "Melakarta Raga Name",
    "KaTaPaYaDi Numeric Value",
    "Mathematical Constants & OEIS Sequence Identifier Results",
    "Verified Sanskrit Sentences"
  ];

  const rows = [headers.map(escapeCSVField).join(",")];
  logs.forEach((row, idx) => {
    rows.push([
      idx + 1,
      row.input,
      row.personalShrutiHz,
      row.ragaNumber,
      row.ragaName,
      row.katapayadiValue,
      row.mathPatterns,
      row.verifiedSentences
    ].map(escapeCSVField).join(","));
  });

  const csvContent = "\uFEFF" + rows.join("\r\n");
  const blob = new Blob([csvContent], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `katapayadi-research-export-${new Date().toISOString().slice(0, 10)}.csv`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
  document.getElementById("statusBar").textContent = `Exported ${logs.length} research row(s) to CSV!`;
}

let shrutiMode = "fixed";
let selectedTonicHz = 146.83;
let currentPersonalSonic = computePersonalSonicShruti(52, 111652);

function updateRagaDisplay(syncReverse = true) {
  try {
    const inputEl = document.getElementById("nameInput");
    const val = inputEl ? inputEl.value : "प्रशान्त उपाध्याय";
    const counterEl = document.getElementById("charCounter");
    if (counterEl) counterEl.textContent = `${val.length.toLocaleString()} / 2,000 chars`;

    const { ragaNum, rawNum, reversedStr, tokens, reversedText } = decodeKatapayadi(val);
    const info = getRagaDetails(ragaNum);
    const tala = analyzeChandasTala(val);
    const vedic = analyzeVedicSvaraContour(val);
    currentPersonalSonic = computePersonalSonicShruti(ragaNum, rawNum);

    const pBtn = document.getElementById("personalShrutiBtn");
    if (pBtn) {
      pBtn.dataset.hz = String(currentPersonalSonic.tonicHz);
      pBtn.innerHTML = `Personal<br/>${currentPersonalSonic.tonicHz} Hz`;
    }

    if (shrutiMode === "personal") {
      selectedTonicHz = currentPersonalSonic.tonicHz;
    }

    document.getElementById("chakraLabel").textContent = `Chakra ${info.chakraNumber} • ${info.chakraName}`;
    document.getElementById("ragaTitle").textContent = `Raga #${info.number} — ${info.name}`;
    document.getElementById("swaraLabel").textContent = info.swaraText;
    document.getElementById("chandasBadge").textContent = `Chandas Tāla: ${tala.talaName} • Legato Gāyaki Phrasing`;
    const vedicBadgeEl = document.getElementById("vedicSvaraBadge");
    if (vedicBadgeEl) {
      vedicBadgeEl.textContent = vedic.summary;
    }
    renderAksaraDecompositionGrid(tokens);
    document.getElementById("reversedDisplay").textContent = reversedText;

    const octText = currentPersonalSonic.octaves
      .map(hz => hz === currentPersonalSonic.tonicHz ? `${hz} Hz (Sa)` : `${hz} Hz`)
      .join(" • ");
    document.getElementById("sonicShrutiDisplay").textContent =
      `Personal Sonic Shruti: ${ragaNum} × 2¹² = ${currentPersonalSonic.twelfthOctaveHz.toLocaleString()} Hz → Folded Octaves: ${octText}`;

    if (syncReverse) {
      const targetBox = document.getElementById("targetNumberInput");
      if (targetBox) {
        targetBox.value = reversedStr;
        updateReverseGenerator();
      }
    }

    const localTags = detectLocalPatterns(reversedStr);
    renderPatternTags(
      localTags,
      localTags.length
        ? `Detected ${localTags.length} local mathematical pattern(s) — querying mpmath & OEIS API...`
        : "Querying mpmath high-precision constants & OEIS API..."
    );
    scheduleRemotePatternLookup(val.trim() || "Ananya", localTags);
    recordCurrentAnalysisToCSV();
  } catch (e) {
    console.error("updateRagaDisplay error:", e);
  }
}

let instGainVal = 0.85;
let bgGainVal = 0.75;
let voiceGainVal = 0.90;

let audioCtx = null;
let instBusGain = null;
let bgBusGain = null;
let isPlaying = false;
let isVoiceSpeaking = false;
let lookaheadIntervalId = null;
let scheduledTracks = [];

function updateVolume(bus, rawPct) {
  const pct = parseInt(rawPct, 10);
  const norm = pct / 100;
  if (bus === "inst") {
    instGainVal = norm;
    document.getElementById("instVolVal").textContent = `${pct}%`;
    if (instBusGain && audioCtx) {
      const target = isVoiceSpeaking ? instGainVal * 0.55 : instGainVal;
      instBusGain.gain.setTargetAtTime(target, audioCtx.currentTime, 0.08);
    }
  } else if (bus === "bg") {
    bgGainVal = norm;
    document.getElementById("bgVolVal").textContent = `${pct}%`;
    if (bgBusGain && audioCtx) {
      bgBusGain.gain.setTargetAtTime(bgGainVal, audioCtx.currentTime, 0.08);
    }
  } else if (bus === "voice") {
    voiceGainVal = norm;
    document.getElementById("voiceVolVal").textContent = `${pct}%`;
  }
}

function selectShruti(btn) {
  document.querySelectorAll(".shruti-btn").forEach(b => b.classList.remove("active"));
  btn.classList.add("active");
  shrutiMode = btn.dataset.mode || "fixed";
  if (shrutiMode === "personal") {
    selectedTonicHz = currentPersonalSonic.tonicHz;
  } else {
    selectedTonicHz = parseFloat(btn.dataset.hz);
  }
  document.getElementById("statusBar").textContent =
    shrutiMode === "personal"
      ? `Personal Sonic Shruti active (${selectedTonicHz} Hz derived from Raga remainder)`
      : `Fixed Shruti selected (${selectedTonicHz} Hz)`;
}

function refreshProBadge() {
  const key = localStorage.getItem("katapayadi_pro_key");
  const badge = document.getElementById("proBadgeBtn");
  if (!badge) return;
  if (key) {
    badge.textContent = "Pro Active ✓";
    badge.classList.add("pro-active");
  } else {
    badge.textContent = "Unlock Pro";
    badge.classList.remove("pro-active");
  }
}

function openLicenseModal() {
  document.getElementById("licenseInput").value = localStorage.getItem("katapayadi_pro_key") || "";
  document.getElementById("licenseModal").classList.add("open");
}

function closeLicenseModal() {
  document.getElementById("licenseModal").classList.remove("open");
}

async function saveLicenseKey() {
  const key = document.getElementById("licenseInput").value.trim();
  if (!key) {
    localStorage.removeItem("katapayadi_pro_key");
    refreshProBadge();
    closeLicenseModal();
    return;
  }

  try {
    const res = await fetch(`${API_BASE_URL}/api/verify`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ key })
    });
    const data = await res.json();
    if (data.valid) {
      localStorage.setItem("katapayadi_pro_key", key);
      refreshProBadge();
      closeLicenseModal();
    } else {
      alert("Invalid Pro License Key.");
    }
  } catch (err) {
    alert(`Could not verify key: ${err.message}`);
  }
}

let guidanceTimers = [];

const GUIDANCE_SCRIPT = [
  { delaySec: 1, text: "Sit or lie down in a comfortable, relaxed position. Softly focus on the center point, or gently close your eyes." },
  { delaySec: 18, text: "Observe your natural breath... inhale slowly... and exhale any tension from your shoulders." },
  { delaySec: 38, text: "Now flow effortlessly with the warm bowed string sustain and the melody of your birth raga." },
  { delaySec: 90, text: "If your mind wanders, softly return your awareness to the root Sa drone and your breath." },
  { delaySec: 180, text: "Let every swara dissolve stress, anchoring you in deep stillness." }
];

function speakCue(text) {
  const caption = document.getElementById("guidanceCaption");
  if (caption) caption.textContent = `"${text}"`;
  if (!document.getElementById("voiceGuideToggle").checked || !("speechSynthesis" in window)) return;
  if (voiceGainVal <= 0.01) return;

  window.speechSynthesis.cancel();
  const utter = new SpeechSynthesisUtterance(text);
  utter.rate = 0.84;
  utter.pitch = 0.95;
  utter.volume = Math.max(0, Math.min(1, voiceGainVal));

  utter.onstart = () => {
    isVoiceSpeaking = true;
    if (instBusGain && audioCtx) {
      instBusGain.gain.setTargetAtTime(instGainVal * 0.55, audioCtx.currentTime, 0.35);
    }
  };
  utter.onend = () => {
    isVoiceSpeaking = false;
    if (instBusGain && audioCtx) {
      instBusGain.gain.setTargetAtTime(instGainVal, audioCtx.currentTime, 0.5);
    }
  };
  utter.onerror = () => {
    isVoiceSpeaking = false;
  };
  window.speechSynthesis.speak(utter);
}

function scheduleVoiceGuidance() {
  clearVoiceGuidance();
  if (!document.getElementById("voiceGuideToggle").checked) {
    document.getElementById("guidanceCaption").textContent = "Voice guidance muted";
    return;
  }
  GUIDANCE_SCRIPT.forEach(cue => {
    const id = setTimeout(() => {
      if (isPlaying) speakCue(cue.text);
    }, cue.delaySec * 1000);
    guidanceTimers.push(id);
  });
}

function clearVoiceGuidance() {
  isVoiceSpeaking = false;
  guidanceTimers.forEach(id => clearTimeout(id));
  guidanceTimers = [];
  if ("speechSynthesis" in window) {
    window.speechSynthesis.cancel();
  }
}

function syncMediaSession(playing, ragaInfo) {
  if (!("mediaSession" in navigator)) return;
  try {
    if (playing && ragaInfo) {
      navigator.mediaSession.metadata = new MediaMetadata({
        title: `Raga #${ragaInfo.number} — ${ragaInfo.name}`,
        artist: "Akṣaranāda — अक्षरनादः",
        album: ragaInfo.chakraName || "Melakarta Raga"
      });
    }
    navigator.mediaSession.playbackState = playing ? "playing" : "paused";
    navigator.mediaSession.setActionHandler("play", () => {
      if (!isPlaying) toggleAudio();
    });
    navigator.mediaSession.setActionHandler("pause", () => {
      if (isPlaying) stopAllAudio();
    });
    navigator.mediaSession.setActionHandler("stop", () => {
      if (isPlaying) stopAllAudio();
    });
  } catch (e) {
    console.warn("MediaSession update skipped:", e);
  }
}

function stopAllAudio() {
  isPlaying = false;
  if (lookaheadIntervalId) {
    clearInterval(lookaheadIntervalId);
    lookaheadIntervalId = null;
  }
  scheduledTracks = [];
  clearVoiceGuidance();
  stopSessionTimer();
  syncMediaSession(false, null);
  if (audioCtx) {
    audioCtx.close().catch(() => {});
    audioCtx = null;
    instBusGain = null;
    bgBusGain = null;
  }
  document.getElementById("playBtn").textContent = "Play Edge Soundscape";
  document.getElementById("guidanceCaption").textContent = "Voice cues ready when playback begins";
}

function createStereoChamberBus(ctx, destination) {
  const dryGain = ctx.createGain();
  const wetGain = ctx.createGain();
  const delayL = ctx.createDelay(1.0);
  const delayR = ctx.createDelay(1.0);
  const fbL = ctx.createGain();
  const fbR = ctx.createGain();
  const dampFilter = ctx.createBiquadFilter();
  const merger = ctx.createChannelMerger(2);

  dryGain.gain.value = 0.88;
  wetGain.gain.value = 0.28;
  delayL.delayTime.value = 0.29;
  delayR.delayTime.value = 0.37;
  fbL.gain.value = 0.42;
  fbR.gain.value = 0.42;

  dampFilter.type = "lowpass";
  dampFilter.frequency.value = 2100;

  const inputNode = ctx.createGain();
  inputNode.connect(dryGain).connect(destination);

  inputNode.connect(dampFilter);
  dampFilter.connect(delayL);
  dampFilter.connect(delayR);

  delayL.connect(fbR).connect(delayR);
  delayR.connect(fbL).connect(delayL);

  delayL.connect(merger, 0, 0);
  delayR.connect(merger, 0, 1);
  merger.connect(wetGain).connect(destination);

  return inputNode;
}

function buildVadiSamvadiPhrases(rawName, katapayadiDigits, scaleLength, vedicCfg) {
  let seed = 0;
  for (let i = 0; i < rawName.length; i++) {
    seed = (seed * 37 + rawName.charCodeAt(i)) >>> 0;
  }
  const nextRand = () => {
    seed = (seed * 1664525 + 1013904223) >>> 0;
    return seed / 4294967296;
  };

  if (vedicCfg && vedicCfg.hasVedicSvara && vedicCfg.phrases && vedicCfg.phrases.length) {
    return { phrases: vedicCfg.phrases, nextRand };
  }

  const phrases = [];
  if (katapayadiDigits && katapayadiDigits.length) {
    const pallavi = [0, ...katapayadiDigits.slice(0, 6).map(d => d % scaleLength), 0];
    phrases.push(pallavi.slice(0, 5));
    if (pallavi.length > 5) phrases.push(pallavi[4]);
  }

  let pos = 0;
  let dir = 1;
  const vadiTargets = new Set([2, 3, 6]);

  while (phrases.length < 18) {
    const len = [3, 4, 5][Math.floor(nextRand() * 3)];
    const phrase = [pos];
    for (let i = 1; i < len; i++) {
      if (nextRand() < 0.22) dir *= -1;
      const step = nextRand() < 0.82 ? 1 : 2;
      let nxt = pos + dir * step;
      if (nxt >= scaleLength - 1) {
        nxt = scaleLength - 1;
        dir = -1;
      } else if (nxt <= 0) {
        nxt = 0;
        dir = 1;
      }
      if (!vadiTargets.has(nxt) && vadiTargets.has(nxt + dir) && nextRand() < 0.45) {
        nxt += dir;
      }
      phrase.push(nxt);
      pos = nxt;
    }
    const nyasaChoices = [0, 2, 4, 7];
    const nyasa = nyasaChoices[Math.floor(nextRand() * nyasaChoices.length)];
    if (phrase[phrase.length - 1] !== nyasa) {
      phrase.push(nyasa);
      pos = nyasa;
    }
    phrases.push(phrase);
  }

  return { phrases, nextRand };
}

function startViolinPedalSa(ctx, dest, tonicHz, padLevel, isPratiMadhyama = false) {
  const now = ctx.currentTime;
  const fifthOrFourthRatio = isPratiMadhyama ? (4 / 3) : 1.5;
  const voices = [
    { freq: tonicHz * 0.5, type: "sine", lfoHz: 0.09, baseGain: padLevel * 0.55, cutoff: 220 },
    { freq: tonicHz * 1.0, type: "triangle", lfoHz: 0.11, baseGain: padLevel * 0.65, cutoff: 300 },
    { freq: tonicHz * fifthOrFourthRatio, type: "sine", lfoHz: 0.07, baseGain: padLevel * 0.18, cutoff: 360 }
  ];

  voices.forEach((v, idx) => {
    const osc = ctx.createOscillator();
    const lpFilter = ctx.createBiquadFilter();
    const hpFilter = ctx.createBiquadFilter();
    const swellGain = ctx.createGain();
    const envGain = ctx.createGain();
    const lfo = ctx.createOscillator();
    const lfoDepth = ctx.createGain();

    osc.type = v.type;
    osc.frequency.value = v.freq;

    lpFilter.type = "lowpass";
    lpFilter.frequency.value = v.cutoff;
    lpFilter.Q.value = 0.65;

    hpFilter.type = "highpass";
    hpFilter.frequency.value = 60;

    swellGain.gain.value = v.baseGain * 0.92;

    envGain.gain.setValueAtTime(0.0001, now);
    envGain.gain.exponentialRampToValueAtTime(1.0, now + 2.2 + idx * 0.25);

    lfo.type = "sine";
    lfo.frequency.value = v.lfoHz;
    lfoDepth.gain.value = v.baseGain * 0.05;

    lfo.connect(lfoDepth).connect(swellGain.gain);
    osc.connect(lpFilter).connect(hpFilter).connect(swellGain).connect(envGain).connect(dest);

    osc.start(now);
    lfo.start(now);
  });
}

function startBackgroundLayer(ctx, dest, bgMode, tonicHz) {
  if (bgMode === "none") return;

  if (bgMode === "gamma_focus" || bgMode === "theta_meditation") {
    const beatHz = bgMode === "gamma_focus" ? 40 : 6;
    const merger = ctx.createChannelMerger(2);
    const oscL = ctx.createOscillator();
    const oscR = ctx.createOscillator();
    const gain = ctx.createGain();
    oscL.frequency.value = tonicHz;
    oscR.frequency.value = tonicHz + beatHz;
    gain.gain.value = 0.06;
    oscL.connect(merger, 0, 0);
    oscR.connect(merger, 0, 1);
    merger.connect(gain).connect(dest);
    oscL.start();
    oscR.start();
    return;
  }

  const bufSize = ctx.sampleRate * 4;
  const noiseBuf = ctx.createBuffer(1, bufSize, ctx.sampleRate);
  const data = noiseBuf.getChannelData(0);
  for (let i = 0; i < bufSize; i++) {
    const r = Math.random() * 2 - 1;
    if (bgMode === "rain" && Math.random() < 0.0015) {
      data[i] = r * 0.9;
    } else if (bgMode === "fire" && Math.random() < 0.0008) {
      data[i] = r * 1.4;
    } else {
      data[i] = r * 0.35;
    }
  }

  const src = ctx.createBufferSource();
  src.buffer = noiseBuf;
  src.loop = true;

  const filter = ctx.createBiquadFilter();
  const gain = ctx.createGain();

  if (bgMode === "white_noise") {
    filter.type = "lowpass";
    filter.frequency.value = 1400;
    gain.gain.value = 0.07;
  } else if (bgMode === "river") {
    filter.type = "bandpass";
    filter.frequency.value = 520;
    filter.Q.value = 1.4;
    gain.gain.value = 0.16;
    const lfo = ctx.createOscillator();
    const lfoGain = ctx.createGain();
    lfo.frequency.value = 0.16;
    lfoGain.gain.value = 180;
    lfo.connect(lfoGain).connect(filter.frequency);
    lfo.start();
  } else if (bgMode === "rain") {
    filter.type = "bandpass";
    filter.frequency.value = 1900;
    filter.Q.value = 0.7;
    gain.gain.value = 0.11;
  } else if (bgMode === "fire") {
    filter.type = "lowpass";
    filter.frequency.value = 260;
    gain.gain.value = 0.22;
  }

  src.connect(filter).connect(gain).connect(dest);
  src.start();
}

function schedulePhraseAtHardwareTime(ctx, track, startTime) {
  const { dest, scale, phrases, nextRand, profile, octaveMult, gainVal, moodConfig, spacingMult } = track;
  const phrase = phrases[track.phraseIdx % phrases.length];
  track.phraseIdx++;

  const isPlucked = ["sitar", "veena", "santoor"].includes(profile);
  const isNada = (profile === "nadaswaram");

  if (isPlucked) {
    let offsetSec = 0;
    phrase.forEach((scalePos, nIdx) => {
      const isLast = nIdx === phrase.length - 1;
      const semi = scale[scalePos % scale.length];
      const targetFreq = selectedTonicHz * 2 * octaveMult * SEMITONE_RATIOS[semi];
      const baseDur = (isLast ? moodConfig.hold : moodConfig.choices[Math.floor(nextRand() * moodConfig.choices.length)]) *
                      (profile === "santoor" ? 0.72 : 0.90);

      const startT = startTime + offsetSec;
      const osc = ctx.createOscillator();
      const overtone = ctx.createOscillator();
      const filter = ctx.createBiquadFilter();
      const gain = ctx.createGain();
      const overtoneGain = ctx.createGain();

      if (profile === "sitar") {
        osc.type = "sawtooth";
        overtone.type = "triangle";
        overtone.frequency.value = targetFreq * 2;
        overtoneGain.gain.value = 0.24;
        filter.type = "lowpass";
        filter.frequency.setValueAtTime(1650, startT);
        filter.frequency.exponentialRampToValueAtTime(620, startT + baseDur);
      } else if (profile === "veena") {
        osc.type = "triangle";
        overtone.type = "sine";
        overtone.frequency.value = targetFreq * 2;
        overtoneGain.gain.value = 0.18;
        filter.type = "lowpass";
        filter.frequency.setValueAtTime(980, startT);
        filter.frequency.exponentialRampToValueAtTime(440, startT + baseDur);
      } else {
        osc.type = "triangle";
        overtone.type = "sine";
        overtone.frequency.value = targetFreq * 2;
        overtoneGain.gain.value = 0.28;
        filter.type = "lowpass";
        filter.frequency.value = 1900;
      }

      osc.frequency.setValueAtTime(targetFreq, startT);
      const att = profile === "veena" ? 0.05 : 0.025;
      gain.gain.setValueAtTime(0.001, startT);
      gain.gain.exponentialRampToValueAtTime(gainVal, startT + att);
      gain.gain.exponentialRampToValueAtTime(0.001, startT + baseDur + 0.30);

      osc.connect(filter);
      overtone.connect(overtoneGain).connect(filter);
      filter.connect(gain).connect(dest);

      osc.start(startT);
      overtone.start(startT);
      osc.stop(startT + baseDur + 0.34);
      overtone.stop(startT + baseDur + 0.34);

      offsetSec += baseDur * (isLast ? 1.0 : 0.72);
    });

    return offsetSec + moodConfig.breathGap * spacingMult;
  } else {
    const osc = ctx.createOscillator();
    const overtone = ctx.createOscillator();
    const thirdHarmonic = ctx.createOscillator();
    const filter = ctx.createBiquadFilter();
    const phraseGain = ctx.createGain();
    const overtoneGain = ctx.createGain();
    const thirdGain = ctx.createGain();
    const kampitaLfo = ctx.createOscillator();
    const kampitaDepth = ctx.createGain();

  if (isNada) {
    osc.type = "triangle";
    overtone.type = "sine";
    thirdHarmonic.type = "sine";
    overtoneGain.gain.value = 0.16;
    thirdGain.gain.value = 0.07;
    filter.type = "lowpass";
    filter.frequency.value = 880;
    filter.Q.value = 0.72;
  } else {
    osc.type = "sine";
    overtone.type = "triangle";
    thirdHarmonic.type = "sine";
    overtoneGain.gain.value = 0.10;
    thirdGain.gain.value = 0.02;
    filter.type = "lowpass";
    filter.frequency.value = 1220;
  }

  kampitaLfo.type = "sine";
  kampitaLfo.frequency.value = isNada ? 3.4 : 3.6;
  kampitaDepth.gain.value = 0;

    let cursor = startTime;
    phraseGain.gain.setValueAtTime(0.001, startTime);
    const effGlide = moodConfig.glide * (isNada ? 1.45 : 1.0);

    phrase.forEach((scalePos, nIdx) => {
      const isFirst = nIdx === 0;
      const isLast = nIdx === phrase.length - 1;
      const semi = scale[scalePos % scale.length];
      const targetFreq = selectedTonicHz * 2 * octaveMult * SEMITONE_RATIOS[semi];
      const holdDur = isNada ? (moodConfig.hold * 1.25) : moodConfig.hold;
      const segDur = isLast
        ? holdDur
        : moodConfig.choices[Math.floor(nextRand() * moodConfig.choices.length)] * (isNada ? 0.95 : 0.82);

      if (isFirst) {
        osc.frequency.setValueAtTime(targetFreq, cursor);
        overtone.frequency.setValueAtTime(targetFreq * 2, cursor);
        thirdHarmonic.frequency.setValueAtTime(targetFreq * 3, cursor);
        phraseGain.gain.exponentialRampToValueAtTime(gainVal * 0.78, cursor + 0.22);
        phraseGain.gain.linearRampToValueAtTime(gainVal, cursor + segDur * 0.75);
      } else {
        const glideEnd = cursor + Math.min(effGlide, segDur * 0.62);
        osc.frequency.exponentialRampToValueAtTime(targetFreq, glideEnd);
        overtone.frequency.exponentialRampToValueAtTime(targetFreq * 2, glideEnd);
        thirdHarmonic.frequency.exponentialRampToValueAtTime(targetFreq * 3, glideEnd);

        phraseGain.gain.linearRampToValueAtTime(gainVal * 0.68, cursor + 0.04);
        phraseGain.gain.linearRampToValueAtTime(isLast ? gainVal * 1.08 : gainVal, glideEnd + 0.08);
      }

      const hiVib = isNada ? 0.0042 : 0.0085;
      const loVib = isNada ? 0.0012 : 0.0025;
      const vibDepth = [2, 6].includes(scalePos) ? targetFreq * hiVib : targetFreq * loVib;
      kampitaDepth.gain.setValueAtTime(vibDepth, cursor + segDur * 0.35);

      cursor += segDur;
    });

    const totalDur = cursor - startTime;
    phraseGain.gain.exponentialRampToValueAtTime(0.001, cursor + 0.45);

    kampitaLfo.connect(kampitaDepth);
    kampitaDepth.connect(osc.frequency);
    kampitaDepth.connect(overtone.frequency);

    osc.connect(filter);
    overtone.connect(overtoneGain).connect(filter);
    thirdHarmonic.connect(thirdGain).connect(filter);
    filter.connect(phraseGain).connect(dest);

    osc.start(startTime);
    overtone.start(startTime);
    thirdHarmonic.start(startTime);
    kampitaLfo.start(startTime);

    osc.stop(cursor + 0.50);
    overtone.stop(cursor + 0.50);
    thirdHarmonic.stop(cursor + 0.50);
    kampitaLfo.stop(cursor + 0.50);

    return totalDur + moodConfig.breathGap * spacingMult;
  }
}

function schedulePercussionBeatAtHardwareTime(ctx, track, beatTime) {
  const { dest, style, beatSec, gainVal, talaCfg, softOrchestral } = track;
  const cycleLen = talaCfg.cycleLen || 8;
  const accents = new Set(talaCfg.accents || [0, 4, 6]);
  const pattern = talaCfg.pattern || [1, 2, 1, 2];

  const step = track.beatIdx % cycleLen;
  const isAccent = accents.has(step);

  if (!softOrchestral || isAccent) {
    const oscHi = ctx.createOscillator();
    const gainHi = ctx.createGain();
    oscHi.type = "sine";
    oscHi.frequency.setValueAtTime(selectedTonicHz * 2, beatTime);
    oscHi.frequency.exponentialRampToValueAtTime(selectedTonicHz * 1.97, beatTime + 0.22);
    const accentGain = isAccent ? gainVal : gainVal * 0.52;
    gainHi.gain.setValueAtTime(accentGain, beatTime);
    gainHi.gain.exponentialRampToValueAtTime(0.001, beatTime + 0.26);
    oscHi.connect(gainHi).connect(dest);
    oscHi.start(beatTime);
    oscHi.stop(beatTime + 0.28);

    const guruWeight = pattern[track.beatIdx % pattern.length];
    if (isAccent || guruWeight === 2) {
      const oscLo = ctx.createOscillator();
      const gainLo = ctx.createGain();
      oscLo.type = "sine";
      const startBass = selectedTonicHz * (style === "tabla" ? 0.65 : 0.55);
      const endBass = selectedTonicHz * (guruWeight === 2 && step !== 0 ? 0.90 : 0.60);
      oscLo.frequency.setValueAtTime(startBass, beatTime);
      oscLo.frequency.exponentialRampToValueAtTime(endBass, beatTime + 0.28);
      gainLo.gain.setValueAtTime(gainVal * (step === 0 ? 1.15 : 0.85), beatTime);
      gainLo.gain.exponentialRampToValueAtTime(0.001, beatTime + 0.34);
      oscLo.connect(gainLo).connect(dest);
      oscLo.start(beatTime);
      oscLo.stop(beatTime + 0.36);
    }
  }

  track.beatIdx++;
  return beatSec;
}

function startWebAudioLookaheadScheduler(ctx) {
  if (lookaheadIntervalId) {
    clearInterval(lookaheadIntervalId);
  }
  const LOOKAHEAD_HORIZON_SEC = 1.6;

  const pumpQueue = () => {
    if (!isPlaying || !audioCtx) return;
    if (audioCtx.state === "suspended") {
      audioCtx.resume().catch(() => {});
    }
    const now = audioCtx.currentTime;
    scheduledTracks.forEach(track => {
      if (track.nextTime < now - 0.5) {
        track.nextTime = now + 0.08;
      }
      while (track.nextTime < now + LOOKAHEAD_HORIZON_SEC) {
        const delta = track.kind === "melodic"
          ? schedulePhraseAtHardwareTime(audioCtx, track, track.nextTime)
          : schedulePercussionBeatAtHardwareTime(audioCtx, track, track.nextTime);
        track.nextTime += Math.max(0.15, delta);
      }
    });
  };

  pumpQueue();
  lookaheadIntervalId = setInterval(pumpQueue, 100);
}

function toggleAudio() {
  if (isPlaying) {
    stopAllAudio();
    return;
  }

  if ("audioSession" in navigator) {
    try {
      navigator.audioSession.type = "playback";
    } catch (e) {
      console.warn("audioSession.type assignment skipped:", e);
    }
  }

  try {
    isPlaying = true;
    document.getElementById("playBtn").textContent = "Stop Soundscape";
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    audioCtx = new AudioCtx();
    if (audioCtx.state === "suspended") {
      audioCtx.resume();
    }

    instBusGain = audioCtx.createGain();
    instBusGain.gain.value = instGainVal;
    instBusGain.connect(audioCtx.destination);

    bgBusGain = audioCtx.createGain();
    bgBusGain.gain.value = bgGainVal;
    bgBusGain.connect(audioCtx.destination);

    const chamberBus = createStereoChamberBus(audioCtx, instBusGain);

    const rawName = document.getElementById("nameInput").value.trim() || "Ananya";
    const { ragaNum, rawNum, digits } = decodeKatapayadi(rawName);
    const raga = getRagaDetails(ragaNum);
    const talaCfg = analyzeChandasTala(rawName);
    const vedicCfg = analyzeVedicSvaraContour(rawName);
    if (shrutiMode === "personal") {
      selectedTonicHz = computePersonalSonicShruti(ragaNum, rawNum).tonicHz;
    }

    const scale = raga.semitones;
    const instrument = document.getElementById("instrumentSelect").value;
    const bgMode = document.getElementById("bgSelect").value;
    const mood = document.getElementById("moodSelector").value;

    const moodConfig = {
      alapana:  { choices: [0.95, 1.35, 1.85], hold: 2.3, glide: 0.32, breathGap: 1.15, beatSec: 1.25 },
      balanced: { choices: [0.55, 0.75, 1.10], hold: 1.4, glide: 0.18, breathGap: 0.75, beatSec: 0.78 },
      tillana:  { choices: [0.32, 0.42, 0.55], hold: 0.80, glide: 0.08, breathGap: 0.38, beatSec: 0.45 }
    }[mood] || { choices: [0.55, 0.75, 1.10], hold: 1.4, glide: 0.18, breathGap: 0.75, beatSec: 0.78 };
    
    const isPratiMadhyama = raga.number > 36;
    const now = audioCtx.currentTime;
    const droneRatios = [
      { ratio: 0.5, type: "sine", gain: 0.022 },
      { ratio: isPratiMadhyama ? (4 / 3) : 1.5, type: "sine", gain: 0.015 },
      { ratio: 1.0, type: "triangle", gain: 0.028 },
      { ratio: 2.0, type: "sine", gain: 0.014 }
    ];

  droneRatios.forEach((d, idx) => {
    const osc = audioCtx.createOscillator();
    const lpFilter = audioCtx.createBiquadFilter();
    const hpFilter = audioCtx.createBiquadFilter();
    const gain = audioCtx.createGain();
    osc.type = d.type;
    osc.frequency.value = selectedTonicHz * d.ratio;
    lpFilter.type = "lowpass";
    lpFilter.frequency.value = 340;
    hpFilter.type = "highpass";
    hpFilter.frequency.value = 60;
    gain.gain.setValueAtTime(0.0001, now);
    gain.gain.exponentialRampToValueAtTime(d.gain, now + 1.8 + idx * 0.15);
    osc.connect(lpFilter).connect(hpFilter).connect(gain).connect(instBusGain);
    osc.start(now);
  });

    startBackgroundLayer(audioCtx, bgBusGain, bgMode, selectedTonicHz);

    const { phrases, nextRand } = buildVadiSamvadiPhrases(rawName, digits, scale.length, vedicCfg);
    scheduledTracks = [];

    const addMelodicTrack = (profile, octaveMult, gainVal, spacingMult, startOffset, revPhrases = false) => {
      scheduledTracks.push({
        kind: "melodic",
        dest: chamberBus,
        scale,
        phrases: revPhrases ? phrases.slice().reverse() : phrases,
        nextRand,
        profile,
        octaveMult,
        gainVal,
        moodConfig,
        spacingMult,
        phraseIdx: 0,
        nextTime: now + startOffset
      });
    };

    const addPercTrack = (style, beatSec, gainVal, softOrchestral, startOffset) => {
      scheduledTracks.push({
        kind: "percussion",
        dest: instBusGain,
        style,
        beatSec,
        gainVal,
        talaCfg,
        softOrchestral,
        beatIdx: 0,
        nextTime: now + startOffset
      });
    };

    if (instrument === "tanpura_only") {
      /* Pure Tanpura drone */
    } else if (["flute", "sitar", "veena", "santoor", "nadaswaram"].includes(instrument)) {
      const soloGain = instrument === "nadaswaram" ? 0.125 : 0.16;
      addMelodicTrack(instrument, 1.0, soloGain, 1.0, 0.4, false);
    } else if (["tabla", "mridangam"].includes(instrument)) {
      addPercTrack(instrument, moodConfig.beatSec, 0.13, false, 0.7);
    } else if (instrument === "ensemble") {
      startViolinPedalSa(audioCtx, instBusGain, selectedTonicHz, 0.11, isPratiMadhyama); // ensemble
      addMelodicTrack("flute", 1.0, 0.145, 1.25, 0.5, false);
      addMelodicTrack("sitar", 0.5, 0.105, 1.55, 1.4, true);
      addPercTrack("tabla", moodConfig.beatSec, 0.052, true, 0.8);
    } else if (instrument === "symphony") {
      startViolinPedalSa(audioCtx, instBusGain, selectedTonicHz, 0.125, isPratiMadhyama); // symphony
      addMelodicTrack("nadaswaram", 1.0, 0.105, 1.75, 0.6, false);
      addMelodicTrack("flute", 1.0, 0.125, 1.40, 1.5, false);
      addMelodicTrack("sitar", 1.0, 0.095, 1.65, 2.2, true);
      addMelodicTrack("veena", 0.5, 0.115, 1.55, 1.1, false);
      addMelodicTrack("santoor", 2.0, 0.075, 1.95, 2.8, false);
      addPercTrack("tabla", moodConfig.beatSec, 0.044, true, 0.8);
      addPercTrack("mridangam", moodConfig.beatSec * 2, 0.044, true, 1.2);
    }

    startWebAudioLookaheadScheduler(audioCtx);
    scheduleVoiceGuidance();
    startSessionTimer();
    syncMediaSession(true, raga);
    document.getElementById("statusBar").textContent = `Playing Raga #${raga.number} (${raga.name}) at ${selectedTonicHz} Hz${vedicCfg.hasVedicSvara ? " • Vedic Svara Contour" : ""}`;
  } catch (err) {
    console.error("Audio playback error:", err);
    document.getElementById("statusBar").textContent = `Audio Error: ${err.message}`;
    stopAllAudio();
  }
}

const JOURNEY_KEY = "katapayadi_meditation_journey_v1";
let selectedJourneyLvl = 1;
let timerInterval = null;
let remainingSec = 600;
let elapsedNonStopSec = 0;

function isNonStopSelected() {
  const el = document.getElementById("sessionDurationSelect");
  return el && parseInt(el.value, 10) === 0;
}

function loadJourneyState() {
  try {
    return JSON.parse(localStorage.getItem(JOURNEY_KEY)) || {
      unlockedLevel: 1,
      totalMinutes: 0,
      streakDays: 0,
      lastDate: null
    };
  } catch {
    return { unlockedLevel: 1, totalMinutes: 0, streakDays: 0, lastDate: null };
  }
}

function saveJourneyState(state) {
  localStorage.setItem(JOURNEY_KEY, JSON.stringify(state));
  renderJourneyUI();
}

function renderJourneyUI() {
  const state = loadJourneyState();
  const statsEl = document.getElementById("journeyStats");
  if (statsEl) {
    statsEl.textContent =
      `Unlocked: Lvl ${state.unlockedLevel} • ${state.totalMinutes} Mins • ${state.streakDays} Day Streak`;
  }

  document.querySelectorAll(".lvl-card").forEach(card => {
    const lvl = parseInt(card.dataset.lvl, 10);
    card.classList.toggle("unlocked", lvl <= state.unlockedLevel);
    card.classList.toggle("active", lvl === selectedJourneyLvl);
  });
}

function selectJourneyLevel(lvl) {
  selectedJourneyLvl = lvl;
  renderJourneyUI();
}

function applyJourneyPreset() {
  const instEl = document.getElementById("instrumentSelect");
  const bgEl = document.getElementById("bgSelect");
  const moodEl = document.getElementById("moodSelector");
  const durEl = document.getElementById("sessionDurationSelect");
  const hasPro = Boolean(localStorage.getItem("katapayadi_pro_key"));

  if (selectedJourneyLvl === 1) {
    instEl.value = "tanpura_only";
    bgEl.value = "none";
    moodEl.value = "alapana";
  } else if (selectedJourneyLvl === 2) {
    instEl.value = "flute";
    bgEl.value = "none";
    moodEl.value = "alapana";
  } else if (selectedJourneyLvl === 3) {
    instEl.value = "ensemble";
    bgEl.value = "river";
    moodEl.value = "alapana";
  } else if (selectedJourneyLvl === 4) {
    instEl.value = "symphony";
    bgEl.value = "rain";
    moodEl.value = "alapana";
  } else if (selectedJourneyLvl === 5) {
    selectShruti(document.getElementById("personalShrutiBtn"));
    instEl.value = "symphony";
    bgEl.value = hasPro ? "theta_meditation" : "river";
    moodEl.value = "alapana";
    durEl.value = "900";
    resetSessionTimer();
  }
  document.getElementById("statusBar").textContent = `Applied Level ${selectedJourneyLvl} Meditation Preset`;
}

function formatTime(sec) {
  const m = Math.floor(sec / 60);
  const s = sec % 60;
  return `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
}

function resetSessionTimer() {
  stopSessionTimer();
  elapsedNonStopSec = 0;
  if (isNonStopSelected()) {
    remainingSec = 0;
    document.getElementById("timerDisplay").textContent = "∞ 00:00";
    return;
  }
  remainingSec = parseInt(document.getElementById("sessionDurationSelect").value, 10) || 600;
  document.getElementById("timerDisplay").textContent = formatTime(remainingSec);
}

function stopSessionTimer() {
  if (timerInterval) {
    clearInterval(timerInterval);
    timerInterval = null;
  }
}

function startSessionTimer() {
  stopSessionTimer();
  if (isNonStopSelected()) {
    timerInterval = setInterval(() => {
      if (!isPlaying) {
        stopSessionTimer();
        return;
      }
      elapsedNonStopSec++;
      document.getElementById("timerDisplay").textContent = `∞ ${formatTime(elapsedNonStopSec)}`;
    }, 1000);
    return;
  }

  const totalPlannedSec = parseInt(document.getElementById("sessionDurationSelect").value, 10) || 600;
  if (remainingSec <= 0) remainingSec = totalPlannedSec;

  timerInterval = setInterval(() => {
    if (!isPlaying) {
      stopSessionTimer();
      return;
    }
    remainingSec--;
    document.getElementById("timerDisplay").textContent = formatTime(Math.max(0, remainingSec));

    if (remainingSec <= 0) {
      completeMeditationSession(Math.round(totalPlannedSec / 60));
    }
  }, 1000);
}

let activeWavObjectUrl = null;

// Small curated sample set for pedagogical cadence/theme matching (expand with verified corpus JSON)
const WAV_SCRIPTURE_CORPUS = [
  {
    source: "Ṛgveda 1.1.1",
    theme: "pulse-rhythm",
    cadence: "LGLG",
    text: "अग्निमीळे पुरोहितं यज्ञस्य देवमृत्विजम्",
    gloss: "I praise Agni, the household priest of the sacrifice."
  },
  {
    source: "Bhagavad Gītā 2.47",
    theme: "steady-cadence",
    cadence: "GLGL",
    text: "कर्मण्येवाधिकारस्ते मा फलेषु कदाचन",
    gloss: "Your right is to action alone, never to its fruits."
  },
  {
    source: "Īśa Upaniṣad 1",
    theme: "cosmic-field",
    cadence: "GGLG",
    text: "ईशावास्यमिदं सर्वं यत्किञ्च जगत्यां जगत्",
    gloss: "All this—whatever moves in this moving world—is pervaded by Īśa."
  }
];

function buildKatapayadiSeedFromRagaAndFeatures(ragaNumber, features) {
  const ragaPad = String(Math.max(1, Math.min(72, ragaNumber))).padStart(2, "0");
  const pulsePart = features && features.pulseHz
    ? String(Math.round(features.pulseHz * 100)).padStart(3, "0").slice(-3)
    : "000";
  const pitchPart = features && features.pitchHz
    ? String(Math.round(features.pitchHz)).padStart(3, "0").slice(-3)
    : "000";
  // Keep digits non-zero-led when feeding reverse composers if needed
  const seedDigits = `${ragaPad}${pulsePart}${pitchPart}`;
  return {
    seedDigits,
    reversedForKatapayadi: seedDigits.split("").reverse().join("")
  };
}

function matchScriptureVerse(features, ragaNumber) {
  const pulseHz = features?.pulseHz || 0;
  const preferredTheme = pulseHz > 2.0 ? "pulse-rhythm" : (ragaNumber > 36 ? "cosmic-field" : "steady-cadence");

  let best = WAV_SCRIPTURE_CORPUS[0];
  let bestScore = -1;
  for (const entry of WAV_SCRIPTURE_CORPUS) {
    let score = entry.theme === preferredTheme ? 2 : 0;
    if (features?.pitchHz && entry.source.includes("Ṛgveda")) score += 0.5;
    if (score > bestScore) {
      bestScore = score;
      best = entry;
    }
  }
  return { ...best, matchType: "Cadence/Theme Similarity (Non-Kaṭapayādi)" };
}

const player = document.getElementById("wavPreviewPlayer");
if (player) {
  if (activeWavObjectUrl) URL.revokeObjectURL(activeWavObjectUrl);
  activeWavObjectUrl = URL.createObjectURL(file);
  player.removeAttribute("disabled");
  player.disabled = false;
  player.src = activeWavObjectUrl;
  player.load();
}

async function handleWavUpload(event) {
  const file = event.target.files && event.target.files[0];
  if (!file) return;

  // 1. Play the uploaded WAV immediately via HTML5 audio element
  const player = document.getElementById("wavPreviewPlayer");
  if (player) {
    if (activeWavObjectUrl) URL.revokeObjectURL(activeWavObjectUrl);
    activeWavObjectUrl = URL.createObjectURL(file);
    player.src = activeWavObjectUrl;
    player.load();
  }

  const statusEl = document.getElementById("statusBar");
  const seedEl = document.getElementById("wavKatapayadiSeed");
  const verseEl = document.getElementById("wavVerseOutput");
  const matchEl = document.getElementById("wavScriptureMatch");

  if (statusEl) statusEl.textContent = `Analyzing ${file.name} for Melakarta chroma & pulse...`;

  try {
    const { extractAudioFeaturesFromFile, matchMelakartaFromChroma } = await import("./audio_features.js");
    const seed = buildKatapayadiSeedFromRagaAndFeatures(raga.number, features);
  if (seedEl) {
      seedEl.textContent =
        `Experimental Kaṭapayādi Seed: ${seed.seedDigits} (reversed check: ${seed.reversedForKatapayadi})`;
    }

    const composedText = (typeof beamSearchLocalVerses === "function")
  ? (beamSearchLocalVerses(seed.seedDigits, 1)?.[0]?.text || "")
  : "";
  if (verseEl) {
      verseEl.textContent = composedText
        ? `Composed Candidate: ${composedText}`
        : `Composed Candidate: Local verse composer not bound for seed ${seed.seedDigits}.`;
    }

    const scripture = matchScriptureVerse(features, raga.number);
  if (matchEl) {
      matchEl.textContent =
        `Closest Scripture Match (${scripture.source} — ${scripture.matchType}): ${scripture.text}`;
    }
    const features = await extractAudioFeaturesFromFile(file, { tonicHz: selectedTonicHz });
    const match = matchMelakartaFromChroma(features.chroma, getRagaDetails);
    const raga = getRagaDetails(match.ragaNumber);

    if (statusEl) {
      statusEl.textContent =
        `WAV Match: Rāga #${raga.number} (${raga.name}) • Pulse ${features.pulseHz} Hz (${features.pulseBpm} BPM)`;
    }

    // 2. Melakarta -> Feature-derived Kaṭapayādi seed
    const seed = buildKatapayadiSeedFromRagaAndFeatures(raga.number, features);
    if (seedEl) {
      seedEl.textContent =
        `Experimental Kaṭapayādi Seed: ${seed.seedDigits} (reversed check: ${seed.reversedForKatapayadi}) • ` +
        `Note: 1 Rāga maps to many numbers, so this seed is derived from Rāga + pulse/pitch features.`;
    }

    // 3. Verse creation (reuse your existing beam-search / reverse composer if present)
    let composedText = "";
    if (typeof beamSearchLocalVerses === "function") {
      const candidates = beamSearchLocalVerses(seed.seedDigits, 1);
      if (Array.isArray(candidates) && candidates.length > 0) {
        composedText = candidates[0].text || candidates[0].sanskrit || String(candidates[0]);
      }
    }
    if (verseEl) {
      verseEl.innerHTML = composedText
        ? `<strong>Composed Candidate:</strong> ${composedText}`
        : `<strong>Composed Candidate:</strong> Connect <code>seed.seedDigits</code> to your local verse composer to render a *Kaṭapayādi*-constrained line.`;
    }

    // 4. Scripture similarity match (Ṛgveda / Gītā / Upaniṣad)
    const scripture = matchScriptureVerse(features, raga.number);
    if (matchEl) {
      matchEl.textContent =
        `Closest Scripture Match (${scripture.source} — ${scripture.matchType}): ` +
        `${scripture.text} — ${scripture.gloss}`;
    }
  } catch (err) {
    console.error("WAV analysis failed:", err);
    if (statusEl) statusEl.textContent = `WAV Error: ${err.message}`;
  }
}

const player = document.getElementById("wavPreviewPlayer");
if (player) {
  if (activeWavObjectUrl) URL.revokeObjectURL(activeWavObjectUrl);
  activeWavObjectUrl = URL.createObjectURL(file);
  player.removeAttribute("disabled");
  player.disabled = false;
  player.src = activeWavObjectUrl;
  player.load();
}

async function handleWavUpload(event) {
  const file = event.target.files && event.target.files[0];
  if (!file) return;

  const statusEl = document.getElementById("statusBar");
  if (statusEl) statusEl.textContent = `Analyzing ${file.name} for Melakarta chroma & pulse...`;

  try {
    const { extractAudioFeaturesFromFile, matchMelakartaFromChroma } = await import("./audio_features.js");
    const features = await extractAudioFeaturesFromFile(file, { tonicHz: selectedTonicHz });
    const match = matchMelakartaFromChroma(features.chroma, getRagaDetails);
    const raga = getRagaDetails(match.ragaNumber);

    console.log("Detected Raga:", match, features);
    if (statusEl) {
      statusEl.textContent =
        `WAV Match: Raga #${raga.number} (${raga.name}) • Pulse ${features.pulseHz} Hz (${features.pulseBpm} BPM)`;
    }
  } catch (err) {
    console.error("WAV analysis failed:", err);
    if (statusEl) statusEl.textContent = `WAV Error: ${err.message}`;
  }
}

document.addEventListener("DOMContentLoaded", () => {
  renderCosmicTorusFrame();
  populateTargetRagaDropdown();
  updateRagaDisplay(true);
  refreshProBadge();
  renderJourneyUI();
  resetSessionTimer();
  initCandravakyaEngine();
});

document.addEventListener("visibilitychange", () => {
  if (document.visibilityState === "visible" && isPlaying && audioCtx && audioCtx.state === "suspended") {
    audioCtx.resume().catch(() => {});
  }
});

function completeMeditationSession(minutesCompleted) {
  const state = loadJourneyState();
  const today = new Date().toISOString().slice(0, 10);
  if (state.lastDate !== today) {
    state.streakDays += 1;
    state.lastDate = today;
  }
  state.totalMinutes += minutesCompleted;
  if (selectedJourneyLvl >= state.unlockedLevel && state.unlockedLevel < 5) {
    state.unlockedLevel += 1;
    selectedJourneyLvl = state.unlockedLevel;
  }
  saveJourneyState(state);

  if (document.getElementById("voiceGuideToggle").checked && "speechSynthesis" in window && voiceGainVal > 0.01) {
    const endUtter = new SpeechSynthesisUtterance("Your meditation session is complete. Gently bring your awareness back and open your eyes.");
    endUtter.rate = 0.85;
    endUtter.volume = Math.max(0, Math.min(1, voiceGainVal));
    window.speechSynthesis.speak(endUtter);
  }

  stopAllAudio();
  resetSessionTimer();
  document.getElementById("statusBar").textContent = `Session Complete! +${minutesCompleted} mins logged to your Meditation Journey.`;
}

async function downloadServerFile(apiPath, filename, btn) {
  const origText = btn.textContent;
  const status = document.getElementById("statusBar");
  btn.disabled = true;
  btn.textContent = "Rendering on Server...";
  status.textContent = "Contacting Render DSP Engine (may take ~30s on cold start)...";

  const textInput = document.getElementById("nameInput").value.trim() || "Ananya";
  const bgMode = document.getElementById("bgSelect").value || "none";
  const mood = document.getElementById("moodSelector").value || "alapana";
  const instrument = document.getElementById("instrumentSelect").value || "flute";
  const licenseKey = localStorage.getItem("katapayadi_pro_key") || "";

  const params = new URLSearchParams({ q: textInput });
  if (apiPath === "/api/audio") {
    params.set("shruti_mode", shrutiMode);
    params.set("base_hz", String(selectedTonicHz));
    params.set("duration", licenseKey ? "60" : "30");
    params.set("binaural", bgMode);
    params.set("mood", mood);
    params.set("instrument", instrument);
    params.set("inst_vol", String(instGainVal));
    params.set("bg_vol", String(bgGainVal));
  }
  if (licenseKey) {
    params.set("key", licenseKey);
  }

  try {
    const res = await fetch(`${API_BASE_URL}${apiPath}?${params.toString()}`);

    if (!res.ok) {
      const errData = await res.json().catch(() => ({}));
      throw new Error(errData.detail || `HTTP ${res.status}`);
    }

    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
    status.textContent = `Downloaded ${filename} successfully!`;
  } catch (err) {
    status.textContent = `Error: ${err.message}`;
    alert(`Render Server Error: ${err.message}`);
  } finally {
    btn.disabled = false;
    btn.textContent = origText;
  }
}

document.addEventListener("DOMContentLoaded", () => {
  renderCosmicTorusFrame();
  populateTargetRagaDropdown();
  updateRagaDisplay(true);
  refreshProBadge();
  renderJourneyUI();
  resetSessionTimer();
});
