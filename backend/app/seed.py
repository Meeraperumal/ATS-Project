import json
from pathlib import Path

from sqlalchemy.orm import Session

from app.models import JobSkill, Question, Recruiter, Skill, SkillScore
from app.security import hash_password

SEED_PATH = Path(__file__).resolve().parents[2] / "skills_seed.json"


def load_skills_seed() -> dict:
    data = json.loads(SEED_PATH.read_text(encoding="utf-8"))
    if isinstance(data, list):
        return {
            "version": 1,
            "dimensions": [
                "knowledge",
                "applied_skill",
                "tool",
                "responsibility",
                "context",
                "attribute",
            ],
            "skills": data,
        }
    if "skills" not in data:
        raise ValueError("skills_seed.json must contain a 'skills' array")
    return data


def dimension_order() -> dict[str, int]:
    dims = load_skills_seed().get("dimensions") or []
    return {name: index for index, name in enumerate(dims)}


def seed(db: Session) -> None:
    catalog = load_skills_seed()
    incoming_ids = set()
    for row in catalog["skills"]:
        incoming_ids.add(row["id"])
        existing = db.get(Skill, row["id"])
        if existing is None:
            db.add(Skill(id=row["id"], name=row["name"], dimension=row["dimension"]))
        else:
            existing.name = row["name"]
            existing.dimension = row["dimension"]

    for skill in db.query(Skill).all():
        if skill.id in incoming_ids:
            continue
        in_use = (
            db.query(JobSkill).filter_by(skill_id=skill.id).first()
            or db.query(Question).filter_by(skill_id=skill.id).first()
            or db.query(SkillScore).filter_by(skill_id=skill.id).first()
        )
        if in_use is None:
            db.delete(skill)

    if not db.query(Recruiter).filter_by(email="recruiter@example.com").first():
        db.add(
            Recruiter(
                email="recruiter@example.com",
                password_hash=hash_password("password123"),
            )
        )
    db.commit()
