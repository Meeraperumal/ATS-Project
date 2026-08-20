from pathlib import Path

from fastapi import UploadFile

from app.config import settings


def save_audio(interview_id: str, question_id: str, upload: UploadFile) -> str:
    root = Path(settings.upload_dir)
    folder = root / interview_id
    folder.mkdir(parents=True, exist_ok=True)
    suffix = Path(upload.filename or "answer.webm").suffix or ".webm"
    path = folder / f"{question_id}{suffix}"
    data = upload.file.read()
    path.write_bytes(data)
    return str(path)


def audio_file(interview_id: str, question_id: str, stored_path: str) -> Path:
    path = Path(stored_path)
    if interview_id not in path.parts or question_id not in path.name:
        raise FileNotFoundError("Audio path does not match this interview")
    return path
