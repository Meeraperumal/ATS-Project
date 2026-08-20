from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session, joinedload

from app.db import get_db
from app.deps import current_recruiter
from app.models import Interview, Job, Question, Recruiter, SkillScore
from app.routers.jobs import FRONTEND_ORIGIN, _iso
from app.schemas import InterviewDetailOut, QuestionDetailOut, SkillScoreOut
from app.services.storage import audio_file

router = APIRouter(tags=["interviews"])


@router.get("/interviews/{interview_id}", response_model=InterviewDetailOut)
def interview_detail(
    interview_id: str,
    recruiter: Recruiter = Depends(current_recruiter),
    db: Session = Depends(get_db),
):
    interview = (
        db.query(Interview)
        .options(
            joinedload(Interview.job).joinedload(Job.skills),
            joinedload(Interview.questions).joinedload(Question.skill),
            joinedload(Interview.questions).joinedload(Question.answer),
            joinedload(Interview.skill_scores).joinedload(SkillScore.skill),
        )
        .join(Job)
        .filter(Interview.id == interview_id, Job.recruiter_id == recruiter.id)
        .first()
    )
    if interview is None:
        raise HTTPException(status_code=404, detail="Interview not found")
    return _detail(interview)


@router.get("/interviews/{interview_id}/audio/{question_id}")
def interview_audio(
    interview_id: str,
    question_id: str,
    recruiter: Recruiter = Depends(current_recruiter),
    db: Session = Depends(get_db),
):
    interview = (
        db.query(Interview)
        .options(joinedload(Interview.questions).joinedload(Question.answer))
        .join(Job)
        .filter(Interview.id == interview_id, Job.recruiter_id == recruiter.id)
        .first()
    )
    if interview is None:
        raise HTTPException(status_code=404, detail="Interview not found")
    question = next((q for q in interview.questions if q.id == question_id), None)
    if question is None or question.answer is None or not question.answer.audio_path:
        raise HTTPException(status_code=404, detail="No audio")
    path = audio_file(interview.id, question.id, question.answer.audio_path)
    if not path.exists():
        raise HTTPException(status_code=404, detail="File missing")
    return FileResponse(path)


def _detail(interview: Interview) -> InterviewDetailOut:
    required = {row.skill_id: row.required_rating for row in interview.job.skills}
    scores = []
    for row in interview.skill_scores:
        scores.append(
            SkillScoreOut(
                skill_id=row.skill_id,
                skill_name=row.skill.name,
                required_rating=required.get(row.skill_id, 0),
                rating=row.rating,
                evidence=row.evidence,
            )
        )
    questions = []
    for question in interview.questions:
        answer = question.answer
        questions.append(
            QuestionDetailOut(
                id=question.id,
                position=question.position,
                text=question.text,
                skill_id=question.skill_id,
                skill_name=question.skill.name,
                transcript=answer.transcript if answer else None,
                audio_url=(
                    f"/interviews/{interview.id}/audio/{question.id}"
                    if answer and answer.audio_path
                    else None
                ),
            )
        )
    return InterviewDetailOut(
        id=interview.id,
        status=interview.status,
        job_title=interview.job.title,
        candidate_link=f"{FRONTEND_ORIGIN}/interview/{interview.token}",
        fit_score=interview.fit_score,
        summary=interview.summary,
        skill_scores=scores,
        questions=questions,
    )
