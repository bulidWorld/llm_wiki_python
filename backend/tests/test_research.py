from fastapi.testclient import TestClient

from app.core.errors import AppError
from app.db.session import SessionLocal
from app.services.research_service import ResearchService
from app.services.web_fetcher import FetchedPage
from app.services.web_search_provider import WebSearchResult
from tests.test_sources import create_project


class FakeSearchProvider:
    def __init__(self, results: list[WebSearchResult]) -> None:
        self.results = results

    def search(self, query: str, limit: int | None = None) -> list[WebSearchResult]:
        return self.results[: limit or len(self.results)]


class FakeFetcher:
    def __init__(self, pages: dict[str, str], failures: set[str] | None = None) -> None:
        self.pages = pages
        self.failures = failures or set()

    def fetch(self, url: str) -> FetchedPage:
        if url in self.failures:
            raise ValueError("boom")
        return FetchedPage(
            url=url,
            final_url=url,
            content_type="text/html",
            html=self.pages[url],
        )


def test_create_and_run_research_task_creates_external_source_and_review(client: TestClient) -> None:
    project_id = create_project(client)
    created = client.post(
        f"/api/projects/{project_id}/research-tasks",
        json={"title": "向量检索调研", "query": "vector search https://example.com/vector"},
    )
    assert created.status_code == 201
    research_task_id = created.json()["id"]

    db = SessionLocal()
    try:
        result = ResearchService(
            db,
            search_provider=FakeSearchProvider(
                [
                    WebSearchResult(
                        title="Vector Search",
                        url="https://example.com/vector",
                        snippet="intro",
                    )
                ]
            ),
            web_fetcher=FakeFetcher(
                {
                    "https://example.com/vector": """
                    <html><head><title>Vector Search</title></head>
                    <body><main><p>Vector search maps text into embeddings.</p></main></body></html>
                    """
                }
            ),
        ).run_task(research_task_id)
    finally:
        db.close()

    assert result["source_ids"]
    assert result["review_item_id"]

    task = client.get(f"/api/research-tasks/{research_task_id}")
    assert task.status_code == 200
    assert task.json()["status"] == "success"
    assert task.json()["result"]["fetched"][0]["source_id"] == result["source_ids"][0]

    sources = client.get(f"/api/projects/{project_id}/sources")
    assert sources.status_code == 200
    assert sources.json()[0]["file_type"] == "html"
    assert sources.json()[0]["status"] == "parsed"

    parsed = client.get(f"/api/sources/{result['source_ids'][0]}/parsed-document")
    assert parsed.status_code == 200
    assert "Vector search maps text into embeddings" in parsed.json()["text_content"]

    review = client.get(
        f"/api/projects/{project_id}/review-items",
        params={"item_type": "knowledge_gap", "status": "open"},
    )
    assert review.status_code == 200
    assert review.json()[0]["suggestion"]["origin"] == "deep_research"


def test_research_run_api_creates_worker_task(client: TestClient) -> None:
    project_id = create_project(client)
    created = client.post(
        f"/api/projects/{project_id}/research-tasks",
        json={"title": "无搜索配置", "query": "plain query"},
    )
    assert created.status_code == 201

    run = client.post(f"/api/research-tasks/{created.json()['id']}/run")
    assert run.status_code == 202
    worker_task = run.json()
    assert worker_task["task_type"] == "deep_research"
    assert worker_task["payload"]["research_task_id"] == created.json()["id"]

    fetched = client.get(f"/api/research-tasks/{created.json()['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["task_id"] == worker_task["id"]


def test_research_records_fetch_failures(client: TestClient) -> None:
    project_id = create_project(client)
    created = client.post(
        f"/api/projects/{project_id}/research-tasks",
        json={"title": "失败抓取", "query": "https://example.com/fail"},
    )
    assert created.status_code == 201

    db = SessionLocal()
    try:
        service = ResearchService(
            db,
            search_provider=FakeSearchProvider(
                [WebSearchResult(title="Broken", url="https://example.com/fail")]
            ),
            web_fetcher=FakeFetcher({}, failures={"https://example.com/fail"}),
        )
        try:
            service.run_task(created.json()["id"])
        except AppError as exc:
            assert exc.message == "候选网页均抓取失败"
    finally:
        db.close()

    fetched = client.get(f"/api/research-tasks/{created.json()['id']}")
    assert fetched.status_code == 200
    data = fetched.json()
    assert data["status"] == "failed"
    assert data["error_message"] == "候选网页均抓取失败"
    assert data["result"]["failed"][0]["url"] == "https://example.com/fail"
