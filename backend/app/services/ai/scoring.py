from typing import TypedDict

from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langgraph.graph import END, START, StateGraph

from app.services.ai.llm import chat_model
from app.services.ai.schemas import SkillRatings, SummaryOut


class ScoringState(TypedDict):
    job_title: str
    required: list[dict]
    answers: list[dict]
    ratings: list[dict]
    fit_score: str
    summary: str


RATING_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You score interview transcripts. Return JSON only.\n{format_instructions}",
        ),
        (
            "human",
            "Job: {job_title}\n"
            "Score ONLY from what the candidate said. Empty or silent answers are rating 1.\n"
            "Off-topic answers are rating 1.\n"
            "SKILL_IDS: {skill_ids}\n"
            "Required skills:\n{required_block}\n"
            "Answers (question, skill, transcript):\n{answers_block}",
        ),
    ]
)

SUMMARY_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "Write a 3-line recruiter summary. Return JSON only.\n{format_instructions}",
        ),
        (
            "human",
            "Job: {job_title}\nFit score: {fit_score}\n"
            "SKILL_IDS: {skill_ids}\n"
            "Ratings: {ratings_block}\nTranscripts:\n{answers_block}",
        ),
    ]
)


def _answers_block(answers: list[dict]) -> str:
    lines = []
    for item in answers:
        transcript = (item.get("transcript") or "").strip() or "[empty]"
        lines.append(
            f"- skill {item['skill_id']} ({item['skill_name']}): Q: {item['question']}\n  A: {transcript}"
        )
    return "\n".join(lines)


def score_skills_node(state: ScoringState) -> dict:
    required = state["required"]
    skill_ids = [s["id"] for s in required]
    parser = PydanticOutputParser(pydantic_object=SkillRatings)
    chain = RATING_PROMPT | chat_model("ratings") | parser
    payload = {
        "job_title": state["job_title"],
        "skill_ids": ", ".join(skill_ids),
        "required_block": "\n".join(
            f"- {s['id']} {s['name']} required {s['required_rating']}/5" for s in required
        ),
        "answers_block": _answers_block(state["answers"]),
        "format_instructions": parser.get_format_instructions(),
    }
    try:
        result = chain.invoke(payload)
        by_id = {row.skill_id: row for row in result.ratings}
        ratings = []
        for skill in required:
            row = by_id.get(skill["id"])
            if row is None:
                ratings.append(
                    {
                        "skill_id": skill["id"],
                        "rating": 1,
                        "evidence": "Model omitted this skill; defaulted to 1.",
                    }
                )
            else:
                ratings.append(row.model_dump())
        return {"ratings": ratings}
    except Exception:
        ratings = []
        for skill in required:
            joined = " ".join(a.get("transcript") or "" for a in state["answers"] if a["skill_id"] == skill["id"])
            empty = not joined.strip() or "No speech" in joined
            ratings.append(
                {
                    "skill_id": skill["id"],
                    "rating": 1 if empty else 3,
                    "evidence": (
                        "No usable transcript for this skill."
                        if empty
                        else "Fallback score after invalid model output; transcript was non-empty."
                    ),
                }
            )
        return {"ratings": ratings}


def compute_fit_node(state: ScoringState) -> dict:
    """Deterministic High / Medium / Low from ratings vs required."""
    required_by_id = {s["id"]: s["required_rating"] for s in state["required"]}
    coverages = []
    big_gap = False
    for row in state["ratings"]:
        need = required_by_id.get(row["skill_id"], 3)
        got = int(row["rating"])
        coverages.append(min(got / need, 1.0))
        if (need - got) > 2:
            big_gap = True
    average = sum(coverages) / len(coverages) if coverages else 0
    if average >= 0.85 and not big_gap:
        fit = "High"
    elif average >= 0.60:
        fit = "Medium"
    else:
        fit = "Low"
    return {"fit_score": fit}


def summarize_node(state: ScoringState) -> dict:
    parser = PydanticOutputParser(pydantic_object=SummaryOut)
    chain = SUMMARY_PROMPT | chat_model("summary") | parser
    try:
        result = chain.invoke(
            {
                "job_title": state["job_title"],
                "fit_score": state["fit_score"],
                "skill_ids": ", ".join(s["id"] for s in state["required"]),
                "ratings_block": "\n".join(
                    f"- {r['skill_id']}: {r['rating']}/5 — {r['evidence']}" for r in state["ratings"]
                ),
                "answers_block": _answers_block(state["answers"]),
                "format_instructions": parser.get_format_instructions(),
            }
        )
        return {"summary": result.summary}
    except Exception:
        return {
            "summary": (
                f"Fit score is {state['fit_score']} based on scored skills.\n"
                "Some answers were thin or missing.\n"
                "Use the transcripts below before making a hiring call."
            )
        }


def build_scoring_graph():
    graph = StateGraph(ScoringState)
    graph.add_node("score_skills", score_skills_node)
    graph.add_node("compute_fit", compute_fit_node)
    graph.add_node("summarize", summarize_node)
    graph.add_edge(START, "score_skills")
    graph.add_edge("score_skills", "compute_fit")
    graph.add_edge("compute_fit", "summarize")
    graph.add_edge("summarize", END)
    return graph.compile()


_scoring_graph = None


def score_interview(job_title: str, required: list[dict], answers: list[dict]) -> ScoringState:
    global _scoring_graph
    if _scoring_graph is None:
        _scoring_graph = build_scoring_graph()
    return _scoring_graph.invoke(
        {
            "job_title": job_title,
            "required": required,
            "answers": answers,
            "ratings": [],
            "fit_score": "Low",
            "summary": "",
        }
    )
