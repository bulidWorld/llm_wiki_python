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


def test_update_wiki_page_ingest_task_summarizes_and_tracks_timeline(client: TestClient) -> None:
    project_id = create_project(client)
    created = client.post(
        f"/api/projects/{project_id}/wiki/pages/ingest-task",
        json={
            "path": "wiki/notes/manual.md",
            "title": "Manual Page",
            "page_type": "note",
            "content_md": (
                "# Manual Page\n\n"
                "Manual wiki edits should be summarized for retrieval. "
                "The ingest pipeline also rebuilds semantic chunks and graph links."
            ),
            "frontmatter": {"type": "note"},
            "source_ids": [],
        },
    )
    assert created.status_code == 202
    created_data = created.json()
    page_id = created_data["page"]["id"]
    task_id = created_data["task"]["id"]

    task = client.get(f"/api/tasks/{task_id}")
    assert task.status_code == 200
    task_data = task.json()
    assert task_data["status"] == "success"
    assert task_data["task_type"] == "ingest_wiki_page"
    assert task_data["result"]["summary"]
    assert task_data["result"]["version_number"] == 1
    assert task_data["result"]["review_item_ids"]
    assert [stage["status"] for stage in task_data["payload"]["timeline"]] == [
        "success",
        "success",
        "success",
        "success",
        "success",
        "success",
        "success",
    ]

    page = client.get(f"/api/wiki/pages/{page_id}")
    assert page.status_code == 200
    assert "Manual wiki edits should be summarized" in page.json()["frontmatter"]["summary"]

    versions = client.get(f"/api/wiki/pages/{page_id}/versions")
    assert versions.status_code == 200
    assert versions.json()[0]["version_number"] == 1
    assert versions.json()[0]["change_reason"] == "wiki_ingest"

    review = client.get(
        f"/api/projects/{project_id}/review-items",
        params={"item_type": "missing_source", "status": "open"},
    )
    assert review.status_code == 200
    assert review.json()[0]["page_id"] == page_id

    chunks = client.get(f"/api/wiki/pages/{page_id}/embeddings")
    assert chunks.status_code == 200
    chunk_data = chunks.json()
    assert chunk_data[0]["chunk_metadata"]["chunk_kind"] == "summary"
    assert "Manual wiki edits should be summarized" in chunk_data[0]["chunk_text"]

    updated = client.put(
        f"/api/wiki/pages/{page_id}/ingest-task",
        json={
            "content_md": (
                "# Manual Page\n\n"
                "The second manual edit receives a fresh summary. "
                "Search should no longer depend on stale page metadata."
            )
        },
    )
    assert updated.status_code == 202

    updated_page = client.get(f"/api/wiki/pages/{page_id}")
    assert updated_page.status_code == 200
    summary = updated_page.json()["frontmatter"]["summary"]
    assert "second manual edit" in summary
    assert "Manual wiki edits should be summarized" not in summary

    updated_versions = client.get(f"/api/wiki/pages/{page_id}/versions")
    assert updated_versions.status_code == 200
    assert [item["version_number"] for item in updated_versions.json()] == [2, 1]


def test_wiki_ingest_quality_check_reports_broken_wikilinks(client: TestClient) -> None:
    project_id = create_project(client)
    created = client.post(
        f"/api/projects/{project_id}/wiki/pages/ingest-task",
        json={
            "path": "wiki/notes/links.md",
            "title": "Links",
            "page_type": "note",
            "content_md": (
                "# Links\n\n"
                "This page links to [[Missing Concept]] while carrying enough content "
                "to pass the short content quality rule."
            ),
            "frontmatter": {"type": "note"},
            "source_ids": [],
        },
    )
    assert created.status_code == 202
    page_id = created.json()["page"]["id"]

    review = client.get(
        f"/api/projects/{project_id}/review-items",
        params={"item_type": "weak_relation", "status": "open"},
    )
    assert review.status_code == 200
    item = review.json()[0]
    assert item["page_id"] == page_id
    assert item["suggestion"]["links"] == ["Missing Concept"]
