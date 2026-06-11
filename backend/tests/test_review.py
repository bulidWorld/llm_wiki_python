from fastapi.testclient import TestClient

from tests.test_embeddings_search import create_wiki_page
from tests.test_sources import create_project


def test_create_filter_and_action_review_items(client: TestClient) -> None:
    project_id = create_project(client)
    page = create_wiki_page(
        client,
        project_id,
        title="Review Target",
        content="# Review Target\n\nNeeds source.",
    )

    created = client.post(
        f"/api/projects/{project_id}/review-items",
        json={
            "page_id": page["id"],
            "item_type": "missing_source",
            "title": "缺少来源",
            "description": "段落没有引用来源",
            "severity": "high",
            "suggestion": {"path": page["path"]},
        },
    )
    assert created.status_code == 201
    item = created.json()
    assert item["status"] == "open"
    assert item["page_id"] == page["id"]

    client.post(
        f"/api/projects/{project_id}/review-items",
        json={
            "item_type": "low_confidence",
            "title": "低置信度",
            "severity": "low",
        },
    )

    filtered = client.get(
        f"/api/projects/{project_id}/review-items",
        params={"item_type": "missing_source", "severity": "high", "status": "open"},
    )
    assert filtered.status_code == 200
    assert [entry["id"] for entry in filtered.json()] == [item["id"]]

    action = client.post(
        f"/api/review-items/{item['id']}/action",
        json={"action": "fix", "comment": "已补充来源引用"},
    )
    assert action.status_code == 200
    assert action.json()["status"] == "fixed"
    assert action.json()["suggestion"]["last_action"]["comment"] == "已补充来源引用"


def test_review_item_validates_refs_and_actions(client: TestClient) -> None:
    first_project_id = create_project(client)
    second_project_id = create_project(client)
    page = create_wiki_page(
        client,
        first_project_id,
        title="Other Project Page",
        content="# Other Project Page",
    )

    wrong_project = client.post(
        f"/api/projects/{second_project_id}/review-items",
        json={
            "page_id": page["id"],
            "item_type": "schema_violation",
            "title": "跨项目引用",
            "severity": "medium",
        },
    )
    assert wrong_project.status_code == 404

    created = client.post(
        f"/api/projects/{first_project_id}/review-items",
        json={
            "item_type": "knowledge_gap",
            "title": "知识空白",
            "severity": "medium",
        },
    )
    assert created.status_code == 201

    invalid_action = client.post(
        f"/api/review-items/{created.json()['id']}/action",
        json={"action": "archive"},
    )
    assert invalid_action.status_code == 422
