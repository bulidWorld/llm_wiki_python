from fastapi.testclient import TestClient

from app.db.session import SessionLocal
from app.services.task_service import TaskService
from app.workers.runner import run_task
from tests.test_sources import create_project


def create_wiki_page(client: TestClient, project_id: str, *, title: str, content: str) -> dict:
    response = client.post(
        f"/api/projects/{project_id}/wiki/pages",
        json={
            "path": f"wiki/notes/{title.lower().replace(' ', '-')}.md",
            "title": title,
            "page_type": "note",
            "content_md": content,
            "frontmatter": {"type": "note"},
            "source_ids": [],
        },
    )
    assert response.status_code == 201
    return response.json()


def test_wiki_page_lifecycle_maintains_embeddings(client: TestClient) -> None:
    project_id = create_project(client)
    page = create_wiki_page(
        client,
        project_id,
        title="Vector Search",
        content="# Vector Search\n\nSemantic retrieval uses embeddings.\n\n## Details\n\nChunks matter.",
    )

    chunks = client.get(f"/api/wiki/pages/{page['id']}/embeddings")
    assert chunks.status_code == 200
    assert len(chunks.json()) == 2
    assert chunks.json()[0]["chunk_metadata"]["path"] == page["path"]
    assert chunks.json()[0]["chunk_metadata"]["page_type"] == "note"

    updated = client.put(
        f"/api/wiki/pages/{page['id']}",
        json={"content_md": "# Vector Search\n\nOnly one compact section."},
    )
    assert updated.status_code == 200

    updated_chunks = client.get(f"/api/wiki/pages/{page['id']}/embeddings")
    assert updated_chunks.status_code == 200
    assert len(updated_chunks.json()) == 1

    deleted = client.delete(f"/api/wiki/pages/{page['id']}")
    assert deleted.status_code == 200

    after_delete = client.get(f"/api/wiki/pages/{page['id']}/embeddings")
    assert after_delete.status_code == 404


def test_rebuild_project_embeddings_and_worker_task(client: TestClient) -> None:
    project_id = create_project(client)
    first = create_wiki_page(
        client,
        project_id,
        title="Embeddings",
        content="# Embeddings\n\nVectors represent meaning.",
    )
    create_wiki_page(
        client,
        project_id,
        title="Parsing",
        content="# Parsing\n\nDocuments become clean Markdown.",
    )

    rebuild = client.post(f"/api/projects/{project_id}/embeddings/rebuild")
    assert rebuild.status_code == 200
    assert rebuild.json()["pages_indexed"] == 2
    assert rebuild.json()["chunks_indexed"] == 2

    db = SessionLocal()
    try:
        task = TaskService(db).create_task(
            project_id=project_id,
            task_type="build_embeddings",
            payload={"page_id": first["id"]},
        )
        task_id = task.id
    finally:
        db.close()

    run_task(task_id)
    fetched = client.get(f"/api/tasks/{task_id}")
    assert fetched.status_code == 200
    assert fetched.json()["status"] == "success"
    assert fetched.json()["result"]["chunks_indexed"] == 1


def test_keyword_vector_and_hybrid_search(client: TestClient) -> None:
    project_id = create_project(client)
    vector_page = create_wiki_page(
        client,
        project_id,
        title="Semantic Retrieval",
        content="# Semantic Retrieval\n\nEmbeddings and vector search find related meaning.",
    )
    create_wiki_page(
        client,
        project_id,
        title="Spreadsheet Import",
        content="# Spreadsheet Import\n\nXLSX tables can be parsed into Markdown.",
    )

    keyword = client.post(
        f"/api/projects/{project_id}/search",
        json={"query": "vector search", "mode": "keyword", "limit": 5},
    )
    assert keyword.status_code == 200
    assert keyword.json()["results"][0]["page_id"] == vector_page["id"]
    assert "vector search" in keyword.json()["results"][0]["snippet"].lower()

    vector = client.post(
        f"/api/projects/{project_id}/search",
        json={"query": "meaning embeddings", "mode": "vector", "limit": 5},
    )
    assert vector.status_code == 200
    assert vector.json()["results"][0]["page_id"] == vector_page["id"]
    assert vector.json()["results"][0]["chunk_index"] == 0

    hybrid = client.post(
        f"/api/projects/{project_id}/search",
        json={"query": "semantic vector", "mode": "hybrid", "limit": 5},
    )
    assert hybrid.status_code == 200
    assert hybrid.json()["results"][0]["page_id"] == vector_page["id"]

    empty = client.post(
        f"/api/projects/{project_id}/search",
        json={"query": "", "mode": "hybrid", "limit": 5},
    )
    assert empty.status_code == 422
