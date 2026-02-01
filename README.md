# EduPulse: The Evolving Socratic Voice Tutor (Hackathon v1)

Python-first implementation of the EduPulse backend with a live, testable frontend.

## What’s Included

- Multimodal loop with Emotion Vector, Socratic routing, and Logic-Trace HUD JSON.
- Intent classifier with soft-pivot guardrails.
- MemEvolve-inspired memory (Encode, Store, Retrieve, Manage) in-memory.
- Adversarial Peer Agent and basic metrics dashboard.

## Quick start (Python)

1) Create a virtualenv and install deps:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

2) Configure env:

```bash
cp .env.example .env
```

3) Run the server:

```bash
python -m app.main
```

Server + frontend will run on `http://localhost:8080`.

The demo UI uses manual transcript input and Emotion Vector sliders so you can test the pipeline without realtime audio.
Voice (speech-to-text) uses the browser Speech Recognition API (Chrome recommended), and camera preview runs locally in-browser.

If you see OpenAI client attribute errors, upgrade dependencies:

```bash
pip install --upgrade -r requirements.txt
```

## Endpoints

- `POST /session/start`
- `POST /session/event`
- `POST /session/end`
- `GET /metrics/flush?session_id=...`
- `GET /memory/preview?session_id=...`

## Notes

- Raw video is not handled server-side; only the Emotion Vector metadata should be sent.
- The JS prototype in `src/` remains as a reference, but the primary path is Python.
- For Qdrant integration, replace the in-memory skill node store in `app/memory.py`.
