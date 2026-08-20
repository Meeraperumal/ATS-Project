from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session, joinedload

from app.db import get_db
from app.models import Answer, Interview, Job, JobSkill, Question, SkillScore
from app.schemas import CandidateInterviewOut, CandidateQuestionOut
from app.services.ai.scoring import score_interview
from app.services.ai.transcribe import transcribe_audio
from app.services.storage import save_audio
from app.timeutil import as_utc, utcnow

router = APIRouter(prefix="/candidate", tags=["candidate"])


def _load_by_token(db: Session, token: str) -> Interview:
    interview = (
        db.query(Interview)
        .options(
            joinedload(Interview.job).joinedload(Job.skills).joinedload(JobSkill.skill),
            joinedload(Interview.questions).joinedload(Question.skill),
            joinedload(Interview.questions).joinedload(Question.answer),
        )
        .filter(Interview.token == token)
        .first()
    )
    if interview is None:
        raise HTTPException(status_code=404, detail="This interview link is not valid")
    expires = as_utc(interview.token_expires_at)
    if expires and expires < utcnow():
        if interview.status != "completed":
            interview.status = "expired"
            db.commit()
        raise HTTPException(status_code=410, detail="This interview link has expired")
    if interview.status == "completed":
        raise HTTPException(status_code=410, detail="This interview has already been completed")
    return interview


@router.get("/{token}", response_model=CandidateInterviewOut)
def open_interview(token: str, db: Session = Depends(get_db)):
    interview = _load_by_token(db, token)
    questions = [
        CandidateQuestionOut(
            id=q.id,
            position=q.position,
            text=q.text,
            skill_name=q.skill.name,
            answered=q.answer is not None,
        )
        for q in interview.questions
    ]
    return CandidateInterviewOut(
        job_title=interview.job.title,
        status=interview.status,
        expires_at=as_utc(interview.token_expires_at).isoformat(),
        questions=questions,
    )


@router.post("/{token}/questions/{question_id}/answer")
def submit_answer(
    token: str,
    question_id: str,
    text: str | None = Form(default=None),
    audio: UploadFile | None = File(default=None),
    db: Session = Depends(get_db),
):
    interview = _load_by_token(db, token)
    question = next((q for q in interview.questions if q.id == question_id), None)
    if question is None:
        raise HTTPException(status_code=404, detail="Question not found")

    transcript = (text or "").strip()
    audio_path = None
    if audio is not None and audio.filename:
        audio_path = save_audio(interview.id, question.id, audio)
        if not transcript:
            transcript = transcribe_audio(audio_path, question.skill.name)

    if not transcript and not audio_path:
        raise HTTPException(status_code=400, detail="Record audio or type an answer")

    if not transcript:
        transcript = "[No speech detected]"

    if question.answer:
        question.answer.transcript = transcript
        question.answer.audio_path = audio_path or question.answer.audio_path
    else:
        db.add(Answer(question_id=question.id, transcript=transcript, audio_path=audio_path))

    if interview.status == "not_started":
        interview.status = "in_progress"
    db.commit()
    return {"ok": True, "answered": True}


@router.post("/{token}/complete")
def complete_interview(token: str, db: Session = Depends(get_db)):
    interview = _load_by_token(db, token)
    unanswered = [q for q in interview.questions if q.answer is None]
    if unanswered:
        raise HTTPException(
            status_code=400,
            detail=f"Answer all 5 questions first ({len(unanswered)} left)",
        )

    required = [
        {
            "id": row.skill_id,
            "name": row.skill.name,
            "required_rating": row.required_rating,
        }
        for row in interview.job.skills
    ]
    tested_ids = {q.skill_id for q in interview.questions}
    required = [row for row in required if row["id"] in tested_ids]
    answers = [
        {
            "skill_id": q.skill_id,
            "skill_name": q.skill.name,
            "question": q.text,
            "transcript": q.answer.transcript,
        }
        for q in interview.questions
    ]
    result = score_interview(interview.job.title, required, answers)

    db.query(SkillScore).filter(SkillScore.interview_id == interview.id).delete()
    for row in result["ratings"]:
        db.add(
            SkillScore(
                interview_id=interview.id,
                skill_id=row["skill_id"],
                rating=int(row["rating"]),
                evidence=row["evidence"],
            )
        )
    interview.fit_score = result["fit_score"]
    interview.summary = result["summary"]
    interview.status = "completed"
    db.commit()
    return {"ok": True, "status": "completed"}
