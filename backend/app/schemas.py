from pydantic import BaseModel, Field


class LoginIn(BaseModel):
    email: str
    password: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class SkillOut(BaseModel):
    id: str
    name: str
    dimension: str

    model_config = {"from_attributes": True}


class JobSkillIn(BaseModel):
    skill_id: str
    required_rating: int = Field(ge=1, le=5)


class JobCreateIn(BaseModel):
    title: str
    skills: list[JobSkillIn]


class JobSkillOut(BaseModel):
    skill_id: str
    name: str
    dimension: str
    required_rating: int


class InterviewSummaryOut(BaseModel):
    id: str
    status: str
    created_at: str
    fit_score: str | None = None
    candidate_link: str


class JobOut(BaseModel):
    id: str
    title: str
    created_at: str
    skills: list[JobSkillOut]
    interviews: list[InterviewSummaryOut] = []


class InterviewCreatedOut(BaseModel):
    id: str
    token: str
    candidate_link: str
    expires_at: str


class CandidateQuestionOut(BaseModel):
    id: str
    position: int
    text: str
    skill_name: str
    answered: bool


class CandidateInterviewOut(BaseModel):
    job_title: str
    status: str
    expires_at: str
    questions: list[CandidateQuestionOut]


class SkillScoreOut(BaseModel):
    skill_id: str
    skill_name: str
    required_rating: int
    rating: int
    evidence: str


class QuestionDetailOut(BaseModel):
    id: str
    position: int
    text: str
    skill_id: str
    skill_name: str
    transcript: str | None = None
    audio_url: str | None = None


class InterviewDetailOut(BaseModel):
    id: str
    status: str
    job_title: str
    candidate_link: str
    fit_score: str | None
    summary: str | None
    skill_scores: list[SkillScoreOut]
    questions: list[QuestionDetailOut]
