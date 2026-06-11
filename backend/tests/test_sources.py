from fastapi.testclient import TestClient


def create_project(client: TestClient) -> str:
    response = client.post(
        "/api/projects",
        json={
            "name": "资料测试项目",
            "description": "source tests",
            "purpose": "test upload",
            "schema_text": "source",
        },
    )
    assert response.status_code == 201
    return response.json()["id"]


def test_upload_list_delete_source(client: TestClient) -> None:
    project_id = create_project(client)
    files = {"file": ("notes.md", b"# Notes\nhello", "text/markdown")}

    uploaded = client.post(f"/api/projects/{project_id}/sources/upload", files=files)
    assert uploaded.status_code == 201
    source = uploaded.json()
    assert source["original_filename"] == "notes.md"
    assert source["file_type"] == "md"
    assert source["status"] == "uploaded"
    assert source["duplicate_source_id"] is None

    listed = client.get(f"/api/projects/{project_id}/sources")
    assert listed.status_code == 200
    assert len(listed.json()) == 1

    project = client.get(f"/api/projects/{project_id}")
    assert project.status_code == 200
    assert project.json()["stats"]["sources_count"] == 1

    deleted = client.delete(f"/api/sources/{source['id']}")
    assert deleted.status_code == 200
    assert deleted.json()["status"] == "deleted"

    listed_after_delete = client.get(f"/api/projects/{project_id}/sources")
    assert listed_after_delete.status_code == 200
    assert listed_after_delete.json() == []


def test_duplicate_source_detection(client: TestClient) -> None:
    project_id = create_project(client)

    first = client.post(
        f"/api/projects/{project_id}/sources/upload",
        files={"file": ("a.md", b"same content", "text/markdown")},
    )
    assert first.status_code == 201

    second = client.post(
        f"/api/projects/{project_id}/sources/upload",
        files={"file": ("b.md", b"same content", "text/markdown")},
    )
    assert second.status_code == 201
    assert second.json()["duplicate_source_id"] == first.json()["id"]


def test_reject_unsupported_file(client: TestClient) -> None:
    project_id = create_project(client)
    response = client.post(
        f"/api/projects/{project_id}/sources/upload",
        files={"file": ("archive.zip", b"zip", "application/zip")},
    )
    assert response.status_code == 400
    assert response.json()["code"] == "UNSUPPORTED_FILE_TYPE"

