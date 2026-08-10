import os
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

import agent
import memory
import voice

load_dotenv()


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        memory.ensure_collection()
    except Exception as exc:
        print(f"Qdrant init warning: {exc}")
    yield


app = FastAPI(title="AURA Voice Agent", lifespan=lifespan)

origins = os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in origins],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class VoiceRequest(BaseModel):
    text: str = Field(..., min_length=1)
    user_id: str = Field(default=os.getenv("DEFAULT_USER_ID", "demo_user"))


class VoiceResponse(BaseModel):
    response_text: str
    audio_base64: str
    mime_type: str
    state: str
    current_task: dict | None
    memory_retrieved: bool
    is_correction: bool


@app.get("/api/health")
async def health():
    return {"status": "ok", "service": "AURA"}


@app.post("/api/voice/respond", response_model=VoiceResponse)
async def voice_respond(body: VoiceRequest):
    try:
        agent_result = await agent.process_message(body.user_id, body.text)
        audio_bytes, mime = await voice.generate_speech(agent_result["response"])
        return VoiceResponse(
            response_text=agent_result["response"],
            audio_base64=voice.audio_to_base64(audio_bytes),
            mime_type=mime,
            state=agent_result["state"],
            current_task=agent_result.get("current_task"),
            memory_retrieved=agent_result.get("memory_retrieved", False),
            is_correction=agent_result.get("is_correction", False),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/api/agent/process")
async def agent_process(body: VoiceRequest):
    """Text-only agent endpoint for debugging without Rime."""
    try:
        return await agent.process_message(body.user_id, body.text)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.get("/api/memory/{user_id}")
async def get_memories(user_id: str):
    try:
        return memory.search_memory(user_id, "task", limit=10)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
