from pathlib import Path

from app.config import settings


def transcribe_audio(path: str, skill_name: str) -> str:
    file_path = Path(path)
    if not file_path.exists() or file_path.stat().st_size < 800:
        return "[No speech detected]"

    if settings.openai_api_key:
        from openai import OpenAI

        client = OpenAI(api_key=settings.openai_api_key)
        with file_path.open("rb") as handle:
            result = client.audio.transcriptions.create(model="whisper-1", file=handle)
        text = (result.text or "").strip()
        return text or "[No speech detected]"

    # Fake STT: design is the interface; swap this function when you add Whisper.
    return (
        f"[Simulated transcript] I have used {skill_name} in production. "
        "I described a specific project, the tradeoffs I made, and how I checked the result."
    )
