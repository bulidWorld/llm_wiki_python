from fastapi.testclient import TestClient

from tests.test_sources import create_project


def upload_markdown(client: TestClient, project_id: str) -> str:
    response = client.post(
        f"/api/projects/{project_id}/sources/upload",
        files={"file": ("guide.md", b"# Guide\n\nParsed content", "text/markdown")},
    )
    assert response.status_code == 201
    return response.json()["id"]


def test_parse_markdown_source(client: TestClient) -> None:
    project_id = create_project(client)
    source_id = upload_markdown(client, project_id)

    parsed = client.post(f"/api/sources/{source_id}/parse")
    assert parsed.status_code == 200
    data = parsed.json()
    assert data["source_id"] == source_id
    assert data["parser"] == "text"
    assert "Parsed content" in data["markdown_content"]

    source = client.get(f"/api/sources/{source_id}")
    assert source.status_code == 200
    assert source.json()["status"] == "parsed"
    assert source.json()["parser"] == "text"

    fetched = client.get(f"/api/sources/{source_id}/parsed-document")
    assert fetched.status_code == 200
    assert fetched.json()["id"] == data["id"]


def test_parse_missing_document_returns_404(client: TestClient) -> None:
    project_id = create_project(client)
    source_id = upload_markdown(client, project_id)

    response = client.get(f"/api/sources/{source_id}/parsed-document")
    assert response.status_code == 404
    assert response.json()["code"] == "PARSED_DOCUMENT_NOT_FOUND"

