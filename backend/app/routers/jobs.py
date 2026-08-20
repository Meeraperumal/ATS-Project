from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from app.config import settings
from app.db import get_db
from app.deps import current_recruiter
from app.models import Interview, Job, JobSkill, Question, Recruiter, Skill, default_expiry, new_id
from app.schemas import (
    InterviewCreatedOut,
    JobCreateIn,
    JobOut,
    JobSkillOut,
    InterviewSummaryOut,
    SkillOut,
)
from app.seed import dimension_order
from app.services.ai.questions import generate_questions
from app.timeutil import as_utc

router = APIRouter(tags=["jobs"])

FRONTEND_ORIGIN = "http://localhost:5173"


def _iso(dt) -> str:
    value = as_utc(dt)
    return value.isoformat() if value else ""


def job_to_out(job: Job) -> JobOut:
    skills = []
    for row in job.skills:
        skills.append(
            JobSkillOut(
                skill_id=row.skill_id,
                name=row.skill.name,
                dimension=row.skill.dimension,
                required_rating=row.required_rating,
            )
        )
    interviews = []
    for item in job.interviews:
        interviews.append(
            InterviewSummaryOut(
                id=item.id,
                status=item.status,
                created_at=_iso(item.created_at),
                fit_score=item.fit_score,
                candidate_link=f"{FRONTEND_ORIGIN}/interview/{item.token}",
            )
        )
    return JobOut(
        id=job.id,
        title=job.title,
        created_at=_iso(job.created_at),
        skills=skills,
        interviews=interviews,
    )


@router.get("/skills", response_model=list[SkillOut])
def list_skills(_: Recruiter = Depends(current_recruiter), db: Session = Depends(get_db)):
    skills = db.query(Skill).order_by(Skill.name).all()
    order = dimension_order()
    skills.sort(key=lambda s: (order.get(s.dimension, 99), s.name))
    return skills


@router.get("/jobs", response_model=list[JobOut])
def list_jobs(recruiter: Recruiter = Depends(current_recruiter), db: Session = Depends(get_db)):
    jobs = (
        db.query(Job)
        .options(joinedload(Job.skills).joinedload(JobSkill.skill), joinedload(Job.interviews))
        .filter(Job.recruiter_id == recruiter.id)
        .order_by(Job.created_at.desc())
        .all()
    )
    return [job_to_out(job) for job in jobs]


@router.post("/jobs", response_model=JobOut)
def create_job(
    body: JobCreateIn,
    recruiter: Recruiter = Depends(current_recruiter),
    db: Session = Depends(get_db),
):
    if not body.title.strip():
        raise HTTPException(status_code=400, detail="Title is required")
    if not body.skills:
        raise HTTPException(status_code=400, detail="Pick at least one skill")

    job = Job(title=body.title.strip(), recruiter_id=recruiter.id)
    db.add(job)
    db.flush()
    seen = set()
    for item in body.skills:
        if item.skill_id in seen:
            continue
        skill = db.get(Skill, item.skill_id)
        if skill is None:
            raise HTTPException(status_code=400, detail=f"Unknown skill {item.skill_id}")
        db.add(JobSkill(job_id=job.id, skill_id=skill.id, required_rating=item.required_rating))
        seen.add(item.skill_id)
    db.commit()
    job = (
        db.query(Job)
        .options(joinedload(Job.skills).joinedload(JobSkill.skill), joinedload(Job.interviews))
        .filter(Job.id == job.id)
        .first()
    )
    return job_to_out(job)


@router.get("/jobs/{job_id}", response_model=JobOut)
def get_job(
    job_id: str,
    recruiter: Recruiter = Depends(current_recruiter),
    db: Session = Depends(get_db),
):
    job = (
        db.query(Job)
        .options(joinedload(Job.skills).joinedload(JobSkill.skill), joinedload(Job.interviews))
        .filter(Job.id == job_id, Job.recruiter_id == recruiter.id)
        .first()
    )
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return job_to_out(job)


@router.post("/jobs/{job_id}/interview", response_model=InterviewCreatedOut)
def create_interview(
    job_id: str,
    recruiter: Recruiter = Depends(current_recruiter),
    db: Session = Depends(get_db),
):
    job = (
        db.query(Job)
        .options(joinedload(Job.skills).joinedload(JobSkill.skill))
        .filter(Job.id == job_id, Job.recruiter_id == recruiter.id)
        .first()
    )
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    if not job.skills:
        raise HTTPException(status_code=400, detail="Job has no skills")

    ranked = sorted(job.skills, key=lambda row: row.required_rating, reverse=True)
    skill_payload = [
        {
            "id": row.skill_id,
            "name": row.skill.name,
            "dimension": row.skill.dimension,
            "required_rating": row.required_rating,
        }
        for row in ranked
    ]
    generated = generate_questions(job.title, skill_payload)
    interview = Interview(
        job_id=job.id,
        token=new_id(),
        token_expires_at=default_expiry(settings.interview_token_hours),
        status="not_started",
    )
    db.add(interview)
    db.flush()
    for index, item in enumerate(generated.questions, start=1):
        db.add(
            Question(
                interview_id=interview.id,
                skill_id=item.skill_id,
                text=item.question,
                position=index,
            )
        )
    db.commit()
    db.refresh(interview)
    return InterviewCreatedOut(
        id=interview.id,
        token=interview.token,
        candidate_link=f"{FRONTEND_ORIGIN}/interview/{interview.token}",
        expires_at=_iso(interview.token_expires_at),
    )
