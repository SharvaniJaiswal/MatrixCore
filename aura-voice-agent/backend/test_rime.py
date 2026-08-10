"""Quick validation: POST /api/voice/respond with Rime (requires .env keys)."""
import asyncio
import os
import sys

from dotenv import load_dotenv

load_dotenv()

if not os.getenv("RIME_API_KEY"):
    print("Set RIME_API_KEY in backend/.env first.")
    sys.exit(1)

from voice import generate_speech


async def main():
    text = "Hello! I am AURA, your adaptive voice agent."
    audio, mime = await generate_speech(text)
    out = "test_rime_output.mp3"
    with open(out, "wb") as f:
        f.write(audio)
    print(f"Success: wrote {len(audio)} bytes to {out} ({mime})")


if __name__ == "__main__":
    asyncio.run(main())
