EduPulse End-to-End Solution (Hackathon v1)
==========================================

1) Goals and constraints
------------------------
- Deliver a realtime, multimodal tutor that adapts to cognitive load and affect.
- Keep raw video local; send only derived emotion metadata.
- Prioritize low latency for voice; accuracy for reasoning and pedagogy.
- Maintain a reasoning-first pedagogy with explicit logic traces.

2) System overview (high level)
-------------------------------

Client (web/mobile)
  - Audio capture + camera
  - Local emotion extraction (face landmarks, prosody)
  - Logic-Trace HUD rendering
  - WebRTC connection to Realtime API (speech-to-speech)

Backend (orchestrator)
  - Session state, policy routing
  - Multi-agent coordination (Tutor, Peer, Evaluator)
  - RAG over local curriculum via MCP and embeddings
  - Safety moderation
  - Metrics logging

3) Model map (OpenAI)
---------------------
Realtime speech-to-speech:
  - gpt-4o-realtime-preview (quality) or gpt-4o-mini-realtime-preview (cost)

Speech-to-text (if not using Realtime):
  - gpt-4o-transcribe

Reasoning and pedagogy (text+vision inputs):
  - gpt-4.1 (primary) or gpt-4o (fallback) for highest reasoning quality
  - gpt-4.1-mini or gpt-4o-mini for fast classifiers and scoring

Text-to-speech (if not using Realtime):
  - gpt-4o-mini-tts for low-latency
  - tts-1-hd for higher quality narration

Moderation:
  - omni-moderation-latest (text and image)

Embeddings for retrieval:
  - text-embedding-3-large for best accuracy
  - text-embedding-3-small for cheaper retrieval

4) Core loop (reasoning-first)
------------------------------
Step A: Capture
  - Stream audio to Realtime API (or STT pipeline).
  - Run on-device MediaPipe + ViT for facial landmarks.
  - Extract prosody features (pitch, jitter, pause length).

Step B: Fuse
  - Build an Emotion Vector with windowed stats:
    {
      "valence": -1..1,
      "arousal": 0..1,
      "confusion": 0..1,
      "frustration": 0..1,
      "engagement": 0..1,
      "confidence": 0..1
    }

Step C: Reason
  - Tutor Agent consumes:
    - Student transcript
    - Emotion Vector
    - Prior dialog and skill map
    - RAG context (curriculum snippets)
  - Output must include:
    - reasoning_steps (structured JSON)
    - tutor_action (hint | probe | challenge | break | explain)
    - response_text (student-facing)

Step D: Act
  - If tutor_action == break, offer a short non-academic reset.
  - Otherwise, respond in matched emotional cadence.
  - Render reasoning_steps in Logic-Trace HUD.

Step E: Evaluate
  - Evaluator agent scores:
    - reasoning_to_answer_ratio
    - clarity and step completeness
    - frustration_resolution_rate

5) Multi-agent design (LangGraph / CrewAI)
------------------------------------------
Agents:
  - Tutor: primary pedagogy, Socratic questioning.
  - Peer: intentionally makes common mistakes.
  - Evaluator: scores metrics and triggers break rules.
  - Intent Classifier: routes off-topic or harmful inputs.
  - Manage Gene: updates teaching strategy between sessions.

Routing policy:
  - If frustration > 0.7 for 3 minutes -> tutor_action = break.
  - If reasoning_steps contain gaps -> tutor_action = probe.
  - If confidence high + engagement high -> tutor_action = challenge.

6) Logic-Trace HUD (structured output)
--------------------------------------
Tutor outputs a JSON trace (use a structured output-capable model like gpt-4.1 or gpt-4.1-mini):
  {
    "steps": [
      {"id": "s1", "text": "...", "type": "assumption"},
      {"id": "s2", "text": "...", "type": "inference"}
    ],
    "edges": [
      {"from": "s1", "to": "s2", "label": "because"}
    ],
    "gaps": [
      {"from": "s2", "to": "s4", "missing": "justification"}
    ]
  }

Client renders gaps in amber and prompts the student to explain.

7) Latency-Buffered Emotional Sync
----------------------------------
Realtime path:
  - Use a stable voice for the session.
  - Adjust pace via response length, punctuation, and prompt style.
  - Use a separate text-model call for strict JSON if needed.

Non-realtime path:
  - Use gpt-4o-mini-tts for quick feedback.
  - Switch to tts-1-hd for longer explanations or summaries.

8) Privacy and safety
---------------------
- Facial landmarks are computed locally; only Emotion Vector is sent.
- No raw video stored or uploaded.
- Run omni-moderation-latest on student and tutor content.
- Do not store student audio unless explicitly opted in.

9) Metrics instrumentation
--------------------------
- frustration_resolution_rate: transitions from high->flow within 3 minutes.
- reasoning_to_answer_ratio: token ratio per turn.
- retention_gain: recall tests 24h later vs baseline.
- micro-metrics: gap_clarification_rate, hint_effectiveness, time_to_mastery.
- socratic_purity: ratio of questions asked vs direct answers.

9.1) Intent routing (Gateway Layer)
-----------------------------------
Intent Classifier (gpt-4.1-mini):
  - CORE_LEARNING
  - PEDAGOGICAL_HELP
  - OFF_TOPIC (soft pivot back to curriculum)
  - HARMFUL (refuse + safety guidance)

9.2) MemEvolve memory (Ω)
-------------------------
Genome: Ω = (E, U, R, G)
  - Encode (E): logic gaps and misconceptions into Skill Nodes.
  - Store (U): merge nodes into a skill map (Qdrant optional).
  - Retrieve (R): surface past successes when frustration is high.
  - Manage (G): reflect after sessions and update tutor prompt strategy.

10) API surface (suggested)
---------------------------
POST /session/start
POST /session/event  (emotion vector, transcript, hints used)
POST /session/end
POST /metrics/flush

11) Configuration (policy)
--------------------------
model_policy:
  reasoning:
    primary: gpt-4.1
    fallback: gpt-4o
  realtime:
    primary: gpt-4o-realtime-preview
    fallback: gpt-4o-mini-realtime-preview
  tts:
    primary: gpt-4o-mini-tts
    high_quality: tts-1-hd
  stt:
    primary: gpt-4o-transcribe
  moderation:
    primary: omni-moderation-latest
  embeddings:
    primary: text-embedding-3-large
    cheaper: text-embedding-3-small

12) Minimal implementation plan
-------------------------------
Phase 1 (Hackathon MVP):
  - Realtime speech-to-speech tutor + logic trace JSON
  - Emotion Vector fusion + basic policy routing
  - Peer agent with scripted mistakes

Phase 2:
  - Robust RAG over local curriculum via MCP
  - Evaluator metrics dashboard
  - A/B testing for hint vs probe strategies

Phase 3:
  - Personalized long-term memory with consent
  - Adaptive pacing by topic mastery curves
