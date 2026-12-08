# System Architecture — Personalised Melakarta Raga Soundscape Generator

## 1. Executive Summary
The **Personalised Melakarta Raga Soundscape Generator** is a hybrid edge-first web application and REST API that converts personal names (across 6 scripts) or birth dates into Carnatic **72-Melakarta** ragas via the ancient **Kaṭapayādi** cipher, synthesizing real-time meditative soundscapes, binaural focus tracks, and shareable 1080×1920 social cards.

### Core Design Principles
* **Zero-Database Statelessness:** All raga scale derivations, audio waveforms, graphics, and Pro license verifications are computed deterministically without persistent storage.
* **Edge-First Resilience:** Static delivery on **Cloudflare Pages** with browser-native Web Audio API + HTML5 Canvas ensures 100% uptime even when the Python DSP backend is scaled to zero.
* **In-Memory Streaming:** Audio (`.wav`) and image (`.png`) payloads are generated in RAM (`io.BytesIO`) and streamed directly over HTTP without disk I/O.

---

## 2. High-Level Architecture Diagram

```mermaid
flowchart TB
    subgraph Client["Client Browser (PWA / Web)"]
        UI["Multi-Script UI<br/>(Roman, Devanagari, Kannada, Tamil, Telugu, Malayalam)"]
        WebAudio["Browser Web Audio Synth<br/>(Fallback / Instant Playback)"]
        Canvas["HTML5 Canvas Renderer<br/>(Instant Story Card)"]
        Store["localStorage<br/>(Pro License Token)"]
    end

    subgraph Edge["Cloudflare Edge Network"]
        CF["Cloudflare Pages CDN<br/>(/public/index.html)"]
    end

    subgraph Backend["Containerized Python Service (Cloud Run / Render / Railway)"]
        FastAPI["FastAPI Gateway (api.py)"]
        Engine["Core Domain Engine (raga_engine.py)"]
        DSP["NumPy / SciPy Audio Synth<br/>(Tanpura + Gamaka + Binaural Beats)"]
        PIL["Pillow Graphics Renderer<br/>(1080x1920 PNG Card)"]
        Auth["HMAC-SHA256 License Verifier"]
    end

    subgraph Payments["Payment & Webhook Layer"]
        PG["Razorpay / LemonSqueezy"]
    end

    UI <-->|HTTPS / Static Assets| CF
    UI <-->|Local Synthesis| WebAudio
    UI <-->|Local Export| Canvas
    UI <-->|Token State| Store

    UI -->|GET /api/raga, /api/audio, /api/card| FastAPI
    UI -->|POST /api/verify| FastAPI

    FastAPI --> Engine
    Engine --> DSP
    Engine --> PIL
    Engine --> Auth

    PG -->|Payment Webhook| Auth
```

---

## 3. Repository Structure

```text
katapayadi-raga/
├── ARCHITECTURE.md      # System design, data flows, DSP math, & security specs
├── README.md            # Setup, local development, & deployment guide
├── wrangler.toml        # Cloudflare Pages build & routing configuration
├── Dockerfile           # Production Python 3.11-slim container image
├── requirements.txt     # Python dependencies (FastAPI, NumPy, SciPy, Pillow)
├── raga_engine.py       # Stateless Kaṭapayādi parser, DSP synth, PIL & HMAC engine
├── api.py               # FastAPI REST endpoints & CORS middleware
└── public/
    └── index.html       # Cloudflare Pages single-page frontend
```

---

## 4. Core Subsystem Specifications

### 4.1 Multi-Script Kaṭapayādi Parser (`raga_engine.py`)
The parser normalizes user input into a deterministic integer before mapping it into the 72-Melakarta space:

1. **Numeric Date Mode:** Strips separators (`-`, `/`, `.`) from date inputs (e.g., `14-08-1995` → `14081995`).
2. **Unicode Block Detection:** Inspects code points to route input to the appropriate script table:
   * **Devanagari** (`U+0900`–`U+097F`)
   * **Tamil** (`U+0B80`–`U+0BFF`)
   * **Telugu** (`U+0C00`–`U+0C7F`)
   * **Kannada** (`U+0C80`–`U+0CFF`)
   * **Malayalam** (`U+0D00`–`U+0D7F`)
   * **Roman Transliteration** (longest-digraph-first greedy tokenizer: `kh`, `gh`, `ch`, `jh`, `th`, `dh`, `ph`, `bh`, `sh`, etc.)
3. **Conjunct Consonant Resolution (*Saṁyuktākṣara*):** In Indic scripts, when a consonant is followed by a *halant / virāma* (`्`, `್`, `்`, `్`, `്`), only the **final consonant** of the cluster carries numerical weight, adhering to classical Kaṭapayādi prosody rules.
4. **Right-to-Left Reversal (*Aṅkānāṁ Vāmato Gatiḥ*):** Extracted digits are reversed to form integer $N$, then mapped via:
   $$\text{Melakarta Index} = ((N - 1) \bmod 72) + 1$$

### 4.2 72-Melakarta Mathematical Derivation
From any index $I \in [1, 72]$ (0-indexed $i = I - 1$):
* **Madhyamam ($M$):** $M_1$ (*Śuddha*, ratio $4/3$) if $i < 36$, else $M_2$ (*Prati*, ratio $45/32$).
* **Chakra ($C$):** $C = \lfloor i / 6 \rfloor + 1 \in [1, 12]$.
* **Rishabham–Gandharam Pair:** Determined by $i \bmod 36$ grouped into blocks of 6.
* **Dhaivatam–Nishadam Pair:** Determined by $i \bmod 6$.
* **Just-Intonation Tuning:** All 7 *swaras* are multiplied against the user's chosen tonic *Shruti* $f_0$ (default $D_3 = 146.83\text{ Hz}$).

### 4.3 Stereo DSP & Binaural Audio Synthesizer (`synthesize_soundscape`)
Generates 44.1 kHz, 16-bit stereo PCM audio in memory:
* **Tanpura Drone Layer:** 4 oscillators tuned to lower *Pa* ($0.75 f_0$), upper *Sa* ($2.0 f_0$), detuned upper *Sa* ($2.0018 f_0$ for *jawari* shimmer), and tonic *Sa* ($1.0 f_0$) with rich 2nd/3rd harmonics and slow LFO amplitude modulation.
* **Melodic Voice & Gamaka:** Samples notes from the active Melakarta scale (extended into the lower *mandra* octave) with a 350 ms exponential pitch glide (*gamaka*) from the preceding note, 4.5 Hz delayed vibrato, smooth ADSR envelopes, and stereo panning.
* **Stereo Feedback Delay:** A 380 ms cross-channel delay line simulates acoustic hall resonance.
* **Binaural Brainwave Carrier (Pro Tier):**
  * **Gamma Focus (`40 Hz`):** Left ear = $f_0$, Right ear = $f_0 + 40\text{ Hz}$.
  * **Theta Meditation (`6 Hz`):** Left ear = $f_0$, Right ear = $f_0 + 6\text{ Hz}$.

---

## 5. Sequence Diagrams

### 5.1 Soundscape & Story Card Generation Flow
```mermaid
sequenceDiagram
    actor User
    participant Browser as Cloudflare Pages UI
    participant API as FastAPI (api.py)
    participant Engine as raga_engine.py

    User->>Browser: Enters Name ("Ananya") + Shruti + Binaural Mode
    Browser->>API: GET /api/raga?q=Ananya
    API->>Engine: decode_katapayadi("Ananya") & get_raga_details()
    Engine-->>API: JSON (Index #1, Kanakangi, Scale, Breakdown)
    API-->>Browser: 200 OK (Metadata JSON)

    par Parallel Asset Generation
        Browser->>API: GET /api/audio?q=Ananya&binaural=gamma_focus&key=...
        API->>Engine: verify_license_key() + synthesize_soundscape()
        Engine-->>API: WAV BytesIO Buffer
        API-->>Browser: 200 OK (audio/wav stream)
    and
        Browser->>API: GET /api/card?q=Ananya
        API->>Engine: generate_story_card()
        Engine-->>API: PNG BytesIO Buffer (1080x1920)
        API-->>Browser: 200 OK (image/png stream)
    end
```

### 5.2 Stateless Monetization & License Verification Flow
```mermaid
sequenceDiagram
    actor Customer
    participant PG as Razorpay / LemonSqueezy
    participant Backend as Python Webhook / Admin
    participant Browser as Client App

    Customer->>PG: Completes Pro Upgrade Payment
    PG->>Backend: Webhook (payment.captured / order_created)
    Backend->>Backend: generate_license_key(customer_id, SECRET_KEY)
    Backend-->>Customer: Delivers Key (RAGA-XXXX-XXXX-SIG)
    Customer->>Browser: Pastes License Key
    Browser->>Backend: POST /api/verify { "key": "RAGA-..." }
    Backend->>Backend: Recomputes HMAC-SHA256 & constant-time compare
    Backend-->>Browser: { "valid": true, "tier": "pro" }
    Browser->>Browser: Saves key to localStorage & unlocks Binaural + WAV
```

---

## 6. API Contract Reference (`api.py`)

| Method | Endpoint | Query / Body Params | Auth | Response |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/raga` | `q` (string, required) | Public | `application/json` — Kaṭapayādi breakdown, reversed number, and Melakarta scale. |
| `GET` | `/api/audio` | `q`, `base_hz` (float), `duration` (5–120s), `binaural` (`none`, `gamma_focus`, `theta_meditation`), `key` (optional) | Pro key required if `binaural != none` | `audio/wav` — 44.1 kHz stereo PCM audio stream. |
| `GET` | `/api/card` | `q` (string, required) | Public | `image/png` — 1080×1920 vertical Story card. |
| `POST` | `/api/verify` | JSON `{ "key": "RAGA-..." }` | Public | `application/json` — `{ "valid": bool, "tier": "pro" | "free" }`. |

---

## 7. Security, Performance & Scaling Considerations

* **Constant-Time Signature Verification:** License keys use `hmac.compare_digest()` to prevent timing side-channel attacks. Always rotate `RAGA_LICENSE_SECRET` via environment variables in production.
* **Memory & CPU Bounds:** Audio duration is capped at `120 seconds` per request (`le=120`) to bound NumPy array allocation (~21 MB peak RAM per concurrent 30s stereo synthesis).
* **Horizontal Scaling:** Because `api.py` is 100% stateless, container platforms (Google Cloud Run, Fly.io, Render) can auto-scale instances from `0` to `N` based on concurrent HTTP requests without sticky sessions.
* **CDN Caching:** Public endpoints (`/api/raga`, `/api/card`) are deterministic for any given query `q` and can be cached at the Cloudflare edge using `Cache-Control: public, max-age=86400`.
