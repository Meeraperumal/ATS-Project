from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.prompts import ChatPromptTemplate

from app.services.ai.llm import chat_model
from app.services.ai.schemas import GeneratedQuestions


QUESTION_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You write interview questions. Return JSON only.\n{format_instructions}",
        ),
        (
            "human",
            "Job title: {job_title}\n"
            "Create exactly 5 spoken interview questions.\n"
            "Each question MUST test one of these skills (use the given skill_id):\n"
            "{skills_block}\n"
            "SKILL_IDS: {skill_ids}\n"
            "Do not invent skills. Cover the listed skills; if there are fewer than 5, "
            "ask a second question on the highest-rated skill.",
        ),
    ]
)


def fallback_questions(skill_ids: list[str], skill_names: dict[str, str]) -> GeneratedQuestions:
    chosen = list(skill_ids)
    while len(chosen) < 5:
        chosen.append(skill_ids[len(chosen) % len(skill_ids)])
    items = []
    for skill_id in chosen[:5]:
        name = skill_names.get(skill_id, skill_id)
        items.append(
            {
                "skill_id": skill_id,
                "question": (
                    f"Walk me through how you would apply {name} on the job. "
                    "Give a concrete example from your work."
                ),
            }
        )
    return GeneratedQuestions.model_validate({"questions": items})


def generate_questions(job_title: str, skills: list[dict]) -> GeneratedQuestions:
    """LCEL chain: prompt -> chat model -> Pydantic structured output."""
    skill_ids = [s["id"] for s in skills]
    names = {s["id"]: s["name"] for s in skills}
    skills_block = "\n".join(
        f"- {s['id']} ({s['name']}, {s['dimension']}, required {s['required_rating']}/5)"
        for s in skills
    )
    parser = PydanticOutputParser(pydantic_object=GeneratedQuestions)
    chain = QUESTION_PROMPT | chat_model("questions") | parser
    payload = {
        "job_title": job_title,
        "skills_block": skills_block,
        "skill_ids": ", ".join(skill_ids),
        "format_instructions": parser.get_format_instructions(),
    }
    last_error: Exception | None = None
    for _ in range(2):
        try:
            result = chain.invoke(payload)
            allowed = set(skill_ids)
            for item in result.questions:
                if item.skill_id not in allowed:
                    raise ValueError(f"Unknown skill_id {item.skill_id}")
            return result
        except Exception as exc:  # noqa: BLE001 — we retry then fall back
            last_error = exc
    return fallback_questions(skill_ids, names)
