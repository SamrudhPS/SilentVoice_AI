# SilentVoice_AI

**Empowering Communication. Enabling Independence.**

SilentVoice_AI is an accessibility platform that helps Deaf and hard-of-hearing users communicate in real time. It recognizes American Sign Language (ASL) hand gestures from a live camera, builds natural-language sentences with Groq, speaks them aloud, and can describe the user’s surroundings with vision AI. A Flutter Android shell wraps the same React experience for phone demos.

---

## Features

- **Real-time sign recognition** — MediaPipe Gesture Recognizer (pretrained) plus landmark geometry fallback
- **Sentence builder** — stable gloss buffer → natural English via Groq LLM
- **Text-to-speech & speech-to-text** — Web Speech API on desktop; native Flutter TTS/STT on Android
- **Surroundings mode** — camera frame → Groq vision description for situational awareness
- **Communication bridge** — listen to speech and display live captions
- **Android APK** — Flutter WebView shell with secure asset loading and native speech bridge
- **Auto API discovery** — finds the laptop backend across localhost and LAN IPs

---

## Technologies used

| Layer | Stack |
| --- | --- |
| Frontend | React 18, Vite 8, Tailwind CSS 4, MediaPipe Tasks Vision |
| Backend | Python 3.12, FastAPI, Uvicorn, scikit-learn, NumPy |
| AI | Groq (`llama-3.3-70b-versatile` text, `qwen/qwen3.6-27b` vision) |
| Mobile | Flutter, WebView, `flutter_tts`, `speech_to_text` |
| Gesture ML | MediaPipe Gesture Recognizer + custom landmark geometry classifier |

---

## System architecture

```
┌─────────────────────────────────────────────────────────────┐
│  React UI (Vite) — camera, overlay, modes, captions         │
│  MediaPipe GestureRecognizer (browser WASM)                 │
└──────────────────────────┬──────────────────────────────────┘
                           │ POST /predict  /sentence  /describe
                           │ GET  /health
┌──────────────────────────▼──────────────────────────────────┐
│  FastAPI backend                                            │
│  • Hybrid classifier (MediaPipe labels → gloss + geometry)  │
│  • Temporal gloss smoother                                  │
│  • Groq text + vision clients                               │
└─────────────────────────────────────────────────────────────┘

Android path:
  Flutter WebView → bundled www/ assets → same React UI
                 → JS bridge → native TTS / STT
                 → LAN HTTP → FastAPI on laptop
```

---

## Folder structure

```
SilentVoice_AI/
├── src/                      # React frontend source
│   ├── components/           # UI modes & widgets
│   ├── hooks/                # GestureRecognizer, speech
│   └── services/             # API client + mock fallback
├── backend/                  # FastAPI API + gesture/LLM logic
│   ├── server.py             # HTTP endpoints
│   ├── gesture_map.py        # MediaPipe → gloss mapping
│   ├── gesture_geometry.py   # Landmark fallback classifier
│   ├── groq_client.py        # Sole generative-AI provider
│   ├── .env.example          # Placeholder secrets (commit this)
│   └── models/               # Local model caches (gitignored)
├── signbridge_app/           # Flutter Android wrapper
│   ├── lib/main.dart
│   └── android/app/src/main/assets/www/   # Bundled web build
├── scripts/start_backend.ps1 # Windows backend launcher
├── .env.example              # Frontend env template
├── package.json
└── README.md
```

---

## Installation

### Prerequisites

- **Node.js** 20+ and npm
- **Python** 3.11+ (3.12 recommended)
- **Flutter** SDK (for Android APK builds)
- A **Groq API key** from [console.groq.com/keys](https://console.groq.com/keys)
- Camera + microphone permissions for demos

### Clone

```bash
git clone https://github.com/<YOUR_ORG>/SilentVoice_AI.git
cd SilentVoice_AI
```

---

## Backend setup

```bash
cd backend
python -m venv .venv

# Windows
.\.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
copy .env.example .env          # Windows
# cp .env.example .env          # macOS / Linux
```

Edit `backend/.env` and set `GROQ_API_KEY` to your real key (never commit this file).

Optional: regenerate the geometry Random-Forest artifact (not required for the hybrid demo path):

```bash
python train_geometry.py
```

---

## Frontend setup

```bash
# from repo root
npm install
copy .env.example .env          # Windows
# cp .env.example .env          # macOS / Linux
```

---

## Required environment variables

### Root `.env` (frontend)

| Variable | Purpose | Example placeholder |
| --- | --- | --- |
| `VITE_USE_MOCK` | Use mock API instead of live backend | `false` |
| `VITE_API_BASE` | Default backend URL | `http://localhost:8000` |

### `backend/.env`

| Variable | Purpose | Example placeholder |
| --- | --- | --- |
| `GROQ_API_KEY` | Groq API secret | `your_groq_api_key_here` |
| `GROQ_TEXT_MODEL` | Text model id | `llama-3.3-70b-versatile` |
| `GROQ_VISION_MODEL` | Vision model id | `qwen/qwen3.6-27b` |

> Only `.env.example` files are committed. Real `.env` files are gitignored.

---

## How to run the project

### 1. Start the backend

**Windows (recommended):**

```powershell
powershell -ExecutionPolicy Bypass -File scripts\start_backend.ps1
```

**Manual:**

```bash
cd backend
# activate .venv first
uvicorn server:app --host 0.0.0.0 --port 8000
```

Health check: [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health)

Smoke tests (server must be running):

```bash
cd backend
python smoke_test.py
python test_gesture_map.py
python test_groq_integration.py
```

### 2. Start the frontend (desktop)

```bash
npm run dev
```

Open the printed Vite URL (usually `http://127.0.0.1:5173`). The status pill should show **Connected**.

### 3. Android APK (optional)

Phone and laptop must share the same Wi‑Fi. Allow inbound TCP **8000** on the laptop firewall.

```bash
npm run build
# Copy dist/ → signbridge_app/android/app/src/main/assets/www/
cd signbridge_app
flutter build apk --release --dart-define=SIGNBRIDGE_API=http://YOUR_LAN_IP:8000
```

APK output: `signbridge_app/build/app/outputs/flutter-apk/app-release.apk`

---

## Demo workflow

1. Start the backend, then open the web UI (or install the APK).
2. Confirm the header status shows **Connected**.
3. In **Sign Language Assistance**, allow the camera and hold a pose:

   | Pose | Gloss |
   | --- | --- |
   | Fist | YES |
   | Open palm | STOP |
   | Point up | YOU |
   | Thumbs up | WANT |
   | Thumbs down | NO |
   | Victory (V) | HELP |
   | I-L-Y | THANK YOU |
   | Pinky up | I |
   | Three fingers (W) | WATER |

4. Accepted glosses appear in the sentence draft. Tap **Build sentence** → Groq returns spoken English → TTS plays.
5. Switch to **Communication bridge** to caption live speech (STT).
6. Switch to **Vision assistance** to describe the current camera frame.

---

## Future improvements

- Expand vocabulary beyond the demo gloss set with a fine-tuned sign classifier
- On-device inference for offline mobile use
- Multi-signer / continuous signing (not just held static poses)
- User profiles with preferred voice and caption size
- End-to-end latency telemetry and accuracy evaluation harness
- Internationalization and additional sign languages

---

## Team members

| Name | Role |
| --- | --- |
| _Add name_ | _Role / contribution_ |
| _Add name_ | _Role / contribution_ |
| _Add name_ | _Role / contribution_ |

---

## License

This project is licensed under the [MIT License](LICENSE).
