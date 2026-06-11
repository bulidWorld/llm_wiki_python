from fastapi.testclient import TestClient


def test_health_check(client: TestClient) -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_create_and_list_projects(client: TestClient) -> None:
    payload = {
        "name": "企业知识库",
        "description": "公司内部项目文档",
        "purpose": "沉淀项目知识",
        "schema_text": "source, concept, entity",
    }
    created = client.post("/api/projects", json=payload)
    assert created.status_code == 201
    data = created.json()
    assert data["name"] == payload["name"]
    assert data["stats"]["sources_count"] == 0

    listed = client.get("/api/projects")
    assert listed.status_code == 200
    assert any(item["id"] == data["id"] for item in listed.json())
