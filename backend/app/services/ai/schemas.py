from pydantic import BaseModel, Field


class GeneratedQuestion(BaseModel):
    skill_id: str
    question: str


class GeneratedQuestions(BaseModel):
    questions: list[GeneratedQuestion] = Field(min_length=5, max_length=5)


class SkillRating(BaseModel):
    skill_id: str
    rating: int = Field(ge=1, le=5)
    evidence: str = Field(description="Short quote or paraphrase from the transcript")


class SkillRatings(BaseModel):
    ratings: list[SkillRating]


class SummaryOut(BaseModel):
    summary: str = Field(description="Exactly three short lines about the candidate")
