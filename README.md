# Personalised Melakarta Raga Soundscape Generator

Decode any name (Roman, Devanagari, Kannada, Tamil, Telugu, Malayalam) or birth date via the **Kaṭapayādi** system into its corresponding **72-Melakarta** Carnatic raga, complete with a generative Tanpura + Raga soundscape, 40 Hz / 6 Hz binaural focus tracks, and a 1080×1920 Story card.

See [`ARCHITECTURE.md`](./ARCHITECTURE.md) for system diagrams, DSP math, and API specifications.

## Quick Start

### 1. Deploy Frontend to Cloudflare Pages (Git)
1. Push this repository to GitHub or GitLab.
2. Open **Cloudflare Dashboard → Workers & Pages → Create → Pages → Connect to Git**.
3. Select your repository and configure:
   * **Build command:** *(leave blank)*
   * **Build output directory:** `public`
4. Click **Save and Deploy**.

### 2. Run / Deploy Python FastAPI Backend
```bash
# Local run
pip install -r requirements.txt
export RAGA_LICENSE_SECRET="change-this-production-secret"
uvicorn api:app --host 0.0.0.0 --port 8000

# Docker build & run
docker build -t katapayadi-raga-api .
docker run -p 8000:8000 -e RAGA_LICENSE_SECRET="change-this-production-secret" katapayadi-raga-api
```
