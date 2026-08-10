# AURA

**Adaptive User Response Agent** — a voice AI agent for task continuity with interruption recovery.

## Problem

Voice assistants often lose context when users interrupt, correct, or return to an unfinished task.

## Solution

AURA combines:

- **Rime Coda** for natural voice output
- **Qdrant** for semantic task memory
- **LLM** reasoning for task continuity and correction handling

## Architecture

```
             USER
               │
               ▼
        🎙️ Microphone (Web Speech API)
               │
               ▼
       Speech-to-Text
               │
               ▼
        🤖 AI Agent (FastAPI)
         /         \
        /           \
       ▼             ▼
 Qdrant Memory    Task Logic
       │             │
       └──────┬──────┘
              ▼
        Response Text
              │
              ▼
          Rime Coda
              │
              ▼
          🔊 Voice
              │
              ▼
             USER
```

## Key Feature

**Interruption + task correction recovery**

1. User starts a task ("Book dentist appointment tomorrow after 5 PM")
2. User interrupts while AURA speaks ("Wait — not tomorrow. Saturday.")
3. AURA stops audio, updates Qdrant memory, confirms correction
4. Later: "Continue my unfinished task" → AURA retrieves from Qdrant and resumes

## Demo Flow (60–90 seconds)

| Step | User | AURA |
|------|------|------|
| ① Start | "I need to book a dentist appointment." | "Sure. What day would you prefer?" |
| ② Create | "Tomorrow after 5 PM." | "Got it. Dentist appointment tomorrow after 5 PM." |
| ③ Interrupt | "Wait — not tomorrow. Saturday." | *(stops)* "Got it. Saturday after 5 PM." |
| ④ Resume | "Continue my unfinished task." | *(Qdrant retrieve)* "You wanted a dentist appointment this Saturday after 5 PM. Shall I continue?" |

## Tech Stack

| Layer | Technology |
|-------|------------|
| Frontend | React + Vite |
| Backend | Python + FastAPI |
| AI | OpenAI-compatible LLM |
| Speech Input | Web Speech API |
| Voice Output | Rime Coda |
| Memory | Qdrant |

## Setup

### Prerequisites

- Python 3.11+
- Node.js 18+
- Qdrant (local Docker or Qdrant Cloud)
- API keys: OpenAI (or compatible), Rime

### 1. Qdrant

```bash
docker run -p 6333:6333 qdrant/qdrant
```

Or use [Qdrant Cloud](https://cloud.qdrant.io/) and set `QDRANT_URL` + `QDRANT_API_KEY`.

### 2. Backend

```bash
cd backend
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
# Edit .env with your API keys

uvicorn main:app --reload --port 8000
```

### 3. Frontend

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173

### Environment Variables

| Variable | Description |
|----------|-------------|
| `OPENAI_API_KEY` | LLM API key |
| `OPENAI_MODEL` | Model name (default: gpt-4o-mini) |
| `RIME_API_KEY` | Rime TTS API key |
| `RIME_VOICE` | Voice speaker (default: eva) |
| `QDRANT_URL` | Qdrant server URL |
| `QDRANT_API_KEY` | Qdrant API key (cloud only) |

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/health` | Health check |
| POST | `/api/voice/respond` | Full voice pipeline (agent + Rime) |
| POST | `/api/agent/process` | Text-only agent (debug) |
| GET | `/api/memory/{user_id}` | List user memories |

## Limitations

- Demo uses a single synthetic user (`demo_user`)
- Limited task types (appointment-style tasks)
- No real-world external booking integration
- Embeddings use a lightweight demo vectorizer (swap for production embed model)

## Team Contributions

*(Fill in for submission)*

## License

MIT
