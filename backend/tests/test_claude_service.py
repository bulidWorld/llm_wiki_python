from types import SimpleNamespace

from app.core.config import Settings
from app.services.claude_service import ClaudeService, build_user_prompt
from app.services.context_builder import ContextItem


class FakeMessages:
    def __init__(self) -> None:
        self.request: dict | None = None

    def create(self, **kwargs):
        self.request = kwargs
        return SimpleNamespace(
            model="claude-test-model",
            content=[SimpleNamespace(type="text", text="向量检索会返回相关页面 [1]。")],
            usage=SimpleNamespace(input_tokens=42, output_tokens=12),
        )


def context_item() -> ContextItem:
    return ContextItem(
        page_id="page-1",
        source_id=None,
        title="向量检索",
        path="/vector-search",
        quote="向量检索将文本映射为嵌入并返回相关页面。",
        score=0.9,
        page_type="concept",
    )


def test_claude_service_calls_messages_api_with_retrieved_context() -> None:
    messages = FakeMessages()
    client = SimpleNamespace(messages=messages)
    settings = Settings(
        anthropic_api_key="test-key",
        claude_model="claude-test-model",
        claude_max_tokens=512,
        claude_temperature=0.1,
    )

    answer = ClaudeService(settings=settings, client=client).answer(
        "向量检索如何工作？", [context_item()]
    )

    assert answer.content == "向量检索会返回相关页面 [1]。"
    assert answer.model == "claude-test-model"
    assert answer.input_tokens == 42
    assert answer.output_tokens == 12
    assert messages.request is not None
    assert messages.request["model"] == "claude-test-model"
    assert messages.request["max_tokens"] == 512
    assert "向量检索将文本映射为嵌入" in messages.request["messages"][0]["content"]


def test_build_user_prompt_numbers_context_for_citations() -> None:
    prompt = build_user_prompt("问题", [context_item()])

    assert "问题：\n问题" in prompt
    assert "[1] 标题：向量检索" in prompt
    assert "路径：/vector-search" in prompt
