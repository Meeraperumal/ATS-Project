import json
from typing import Any

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_openai import ChatOpenAI
from pydantic import Field

from app.config import settings


def _last_user_text(messages: list[BaseMessage]) -> str:
    for message in reversed(messages):
        if message.type == "human":
            return message.content if isinstance(message.content, str) else str(message.content)
    return str(messages[-1].content)


class FakeInterviewLLM(BaseChatModel):
    """Returns JSON the Pydantic parsers expect. Used when no API key is set."""

    fake_mode: str = Field(default="questions")

    @property
    def _llm_type(self) -> str:
        return "fake-interview"

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> ChatResult:
        text = _last_user_text(messages)
        payload = self._payload(text)
        return ChatResult(
            generations=[ChatGeneration(message=AIMessage(content=json.dumps(payload)))]
        )

    def _payload(self, prompt: str) -> dict:
        if self.fake_mode == "summary":
            return {
                "summary": (
                    "Candidate covered the asked skills at a working level.\n"
                    "Some answers were generic and lacked concrete examples.\n"
                    "Overall they look hireable for a mid-level bar, with gaps to probe live."
                )
            }
        if self.fake_mode == "ratings":
            skill_ids = _extract_skill_ids(prompt)
            ratings = []
            for i, skill_id in enumerate(skill_ids):
                ratings.append(
                    {
                        "skill_id": skill_id,
                        "rating": 3 if "No speech" not in prompt and "empty" not in prompt.lower() else 1,
                        "evidence": _evidence_for(prompt, skill_id, i),
                    }
                )
            return {"ratings": ratings}

        skill_ids = _extract_skill_ids(prompt)
        while len(skill_ids) < 5:
            skill_ids.append(skill_ids[len(skill_ids) % max(len(skill_ids), 1)] if skill_ids else "python")
        questions = []
        for skill_id in skill_ids[:5]:
            questions.append(
                {
                    "skill_id": skill_id,
                    "question": (
                        f"Tell me about a time you used {skill_id.replace('-', ' ')} "
                        "in a real project. What did you do, and how did you know it worked?"
                    ),
                }
            )
        return {"questions": questions}


def _extract_skill_ids(prompt: str) -> list[str]:
    ids: list[str] = []
    marker = "SKILL_IDS:"
    if marker in prompt:
        chunk = prompt.split(marker, 1)[1].split("\n", 1)[0]
        ids = [part.strip() for part in chunk.split(",") if part.strip()]
    return ids


def _evidence_for(prompt: str, skill_id: str, index: int) -> str:
    if "No speech" in prompt or not prompt.strip():
        return "Transcript was empty or silent; no evidence for this skill."
    label = skill_id.replace("-", " ")
    return f"Candidate mentioned {label} in answer {index + 1}."


def chat_model(mode: str) -> BaseChatModel:
    if settings.openai_api_key:
        return ChatOpenAI(
            model="gpt-4o-mini",
            api_key=settings.openai_api_key,
            temperature=0.3,
        )
    return FakeInterviewLLM(fake_mode=mode)
