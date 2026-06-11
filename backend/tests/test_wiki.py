from fastapi.testclient import TestClient

from tests.test_parsing import upload_markdown
from tests.test_sources import create_project


def test_create_update_delete_wiki_page(client: TestClient) -> None:
    project_id = create_project(client)
    created = client.post(
        f"/api/projects/{project_id}/wiki/pages",
        json={
            "path": "wiki/notes/hello.md",
            "title": "Hello",
            "page_type": "note",
            "content_md": "# Hello",
            "frontmatter": {"type": "note"},
            "source_ids": [],
        },
    )
    assert created.status_code == 201
    page = created.json()
    assert page["content_hash"]

    updated = client.put(
        f"/api/wiki/pages/{page['id']}",
        json={"title": "Hello Updated", "content_md": "# Hello\n\nUpdated"},
    )
    assert updated.status_code == 200
    assert updated.json()["title"] == "Hello Updated"
    assert updated.json()["content_hash"] != page["content_hash"]

    listed = client.get(f"/api/projects/{project_id}/wiki/pages")
    assert listed.status_code == 200
    assert len(listed.json()) == 1

    deleted = client.delete(f"/api/wiki/pages/{page['id']}")
    assert deleted.status_code == 200
    assert deleted.json()["id"] == page["id"]


def test_generate_source_wiki_page(client: TestClient) -> None:
    project_id = create_project(client)
    source_id = upload_markdown(client, project_id)
    parsed = client.post(f"/api/sources/{source_id}/parse")
    assert parsed.status_code == 200

    generated = client.post(f"/api/sources/{source_id}/generate-source-page")
    assert generated.status_code == 200
    page = generated.json()
    assert page["page_type"] == "source"
    assert source_id in page["source_ids"]
    assert "解析内容" in page["content_md"]

    source = client.get(f"/api/sources/{source_id}")
    assert source.status_code == 200
    assert source.json()["status"] == "done"

    project = client.get(f"/api/projects/{project_id}")
    assert project.status_code == 200
    assert project.json()["stats"]["wiki_pages_count"] == 1

