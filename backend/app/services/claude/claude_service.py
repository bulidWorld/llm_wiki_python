from dataclasses import dataclass
from typing import Any

from anthropic import APIError, Anthropic
from starlette import status

from app.core.config import Settings, get_settings
from app.core.errors import AppError
from app.services.context_builder import ContextItem


SYSTEM_PROMPT = """你是 LLM Wiki 的知识库问答助手。
仅依据用户提供的知识库上下文回答问题，不要补充上下文之外的事实。
回答应准确、简洁，并在相关陈述后使用 [1]、[2] 形式标注上下文编号。
如果上下文不足以回答，请明确说明缺少哪些信息。"""


@dataclass(frozen=True)
class ClaudeAnswer:
    content: str
    model: str
    input_tokens: int | None = None
    output_tokens: int | None = None


class ClaudeService:
    def __init__(self, settings: Settings | None = None, client: Any | None = None) -> None:
        self.settings = settings or get_settings()
        self._client = client

    @property
    def enabled(self) -> bool:
        return bool(self.settings.anthropic_api_key or self._client)

    def answer(self, question: str, context_items: list[ContextItem]) -> ClaudeAnswer:
        if not self.enabled:
            raise RuntimeError("ClaudeService requires ANTHROPIC_API_KEY")

        try:
            response = self._get_client().messages.create(
                model=self.settings.claude_model,
                max_tokens=self.settings.claude_max_tokens,
                temperature=self.settings.claude_temperature,
                system=SYSTEM_PROMPT,
                messages=[
                    {
                        "role": "user",
                        "content": build_user_prompt(question, context_items),
                    }
                ],
            )
        except APIError as exc:
            raise AppError(
                code="CLAUDE_API_ERROR",
                message="Claude 服务调用失败",
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail={"error_type": type(exc).__name__},
            ) from exc

        content = "".join(
            block.text for block in response.content if getattr(block, "type", None) == "text"
        ).strip()
        if not content:
            raise AppError(
                code="CLAUDE_EMPTY_RESPONSE",
                message="Claude 未返回文本内容",
                status_code=status.HTTP_502_BAD_GATEWAY,
            )

        usage = getattr(response, "usage", None)
        return ClaudeAnswer(
            content=content,
            model=response.model,
            input_tokens=getattr(usage, "input_tokens", None),
            output_tokens=getattr(usage, "output_tokens", None),
        )

    def _get_client(self) -> Anthropic:
        if self._client is None:
            options: dict[str, Any] = {
                "api_key": self.settings.anthropic_api_key,
                "timeout": self.settings.claude_timeout_seconds,
                "max_retries": 2,
            }
            if self.settings.anthropic_base_url:
                options["base_url"] = self.settings.anthropic_base_url
            self._client = Anthropic(**options)
        return self._client


def build_user_prompt(question: str, context_items: list[ContextItem]) -> str:
    sections = []
    for index, item in enumerate(context_items, start=1):
        sections.append(
            f"[{index}] 标题：{item.title}\n路径：{item.path}\n内容：{item.quote}"
        )
    context = "\n\n".join(sections) or "（没有检索到相关知识库内容）"
    return f"问题：\n{question}\n\n知识库上下文：\n{context}"
