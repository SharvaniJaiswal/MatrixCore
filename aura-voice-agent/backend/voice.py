import os
import base64

import httpx

RIME_API_URL = "https://users.rime.ai/v1/rime-tts"


async def generate_speech(text: str) -> tuple[bytes, str]:
    """Generate speech audio via Rime Coda. Returns (audio_bytes, mime_type)."""
    api_key = os.getenv("RIME_API_KEY")
    if not api_key:
        raise ValueError("RIME_API_KEY is not configured")

    voice = os.getenv("RIME_VOICE", "astra")
    model = os.getenv("RIME_MODEL", "coda")

    payload = {
        "text": text,
        "speaker": voice,
        "modelId": model,
        "lang": "en",
    }

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(
            RIME_API_URL,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
                "Accept": "audio/mp3",
            },
            json=payload,
        )
        if response.status_code != 200:
            raise RuntimeError(f"Rime TTS failed ({response.status_code}): {response.text[:300]}")
        return response.content, "audio/mpeg"


def audio_to_base64(audio_bytes: bytes) -> str:
    return base64.b64encode(audio_bytes).decode("utf-8")
