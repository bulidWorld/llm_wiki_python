from fastapi.testclient import TestClient

from tests.test_embeddings_search import create_wiki_page
from tests.test_sources import create_project


def test_conversation_ask_saves_messages_and_citations(client: TestClient) -> None:
    project_id = create_project(client)
    page = create_wiki_page(
        client,
        project_id,
        title="Citation Search",
        content="# Citation Search\n\nHybrid retrieval returns Wiki pages with snippets.",
    )

    created = client.post(
        f"/api/projects/{project_id}/conversations",
        json={"title": "检索问答"},
    )
    assert created.status_code == 201
    conversation = created.json()
    assert conversation["title"] == "检索问答"

    asked = client.post(
        f"/api/conversations/{conversation['id']}/messages",
        json={"content": "How does hybrid retrieval return citations?", "limit": 3},
    )
    assert asked.status_code == 200
    payload = asked.json()
    assert payload["user_message"]["role"] == "user"
    assert payload["assistant_message"]["role"] == "assistant"
    assert payload["assistant_message"]["citations"]
    assert payload["assistant_message"]["citations"][0]["page_id"] == page["id"]
    assert payload["assistant_message"]["citations"][0]["citation_metadata"]["path"] == page["path"]

    fetched = client.get(f"/api/conversations/{conversation['id']}")
    assert fetched.status_code == 200
    messages = fetched.json()["messages"]
    assert [message["role"] for message in messages] == ["user", "assistant"]
    assert messages[1]["citations"][0]["page_id"] == page["id"]

    listed = client.get(f"/api/projects/{project_id}/conversations")
    assert listed.status_code == 200
    assert listed.json()[0]["id"] == conversation["id"]


def test_stream_chat_returns_token_and_done_events(client: TestClient) -> None:
    project_id = create_project(client)
    create_wiki_page(
        client,
        project_id,
        title="Streaming",
        content="# Streaming\n\nSSE returns token events followed by a done event.",
    )
    created = client.post(f"/api/projects/{project_id}/conversations", json={})
    assert created.status_code == 201
    conversation_id = created.json()["id"]

    with client.stream(
        "POST",
        f"/api/conversations/{conversation_id}/messages/stream",
        json={"content": "What does SSE return?", "limit": 3},
    ) as response:
        assert response.status_code == 200
        body = "".join(response.iter_text())

    assert "event: token" in body
    assert "event: done" in body
    assert "message_id" in body

    fetched = client.get(f"/api/conversations/{conversation_id}")
    assert fetched.status_code == 200
    assert len(fetched.json()["messages"]) == 2
