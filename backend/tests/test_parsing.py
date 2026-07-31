from pathlib import Path

from fastapi.testclient import TestClient
import httpx
import pytest

from app.parsers.base import ParsedPage
from app.core.errors import AppError
from app.core.config import Settings
from app.parsers.pdf_parser import PdfParser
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


def test_pdf_parser_requires_remote_api_url() -> None:
    parser = PdfParser(settings=Settings(pdf_parser_api_url=None))

    with pytest.raises(AppError) as exc:
        parser.parse(path=Path(__file__), original_filename="scan.pdf")
    assert exc.value.message == "PDF 解析接口未配置"


def test_pdf_parser_calls_remote_api(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        assert request.headers["authorization"] == "Bearer test-key"
        body = request.read()
        assert b'name="file"' in body
        assert b"scan.pdf" in body
        return httpx.Response(
            200,
            json={
                "title": "Remote PDF",
                "markdown": "# Remote PDF\n\nParsed from remote service",
                "pages": [{"page_no": 1, "text": "Parsed from remote service"}],
                "metadata": {"engine": "remote-ocr"},
                "parser": "remote-docling",
            },
        )

    transport = httpx.MockTransport(handler)
    real_client = httpx.Client
    monkeypatch.setattr(
        "app.parsers.pdf_parser.httpx.Client",
        lambda *args, **kwargs: real_client(transport=transport),
    )
    parser = PdfParser(
        settings=Settings(
            pdf_parser_api_url="https://parser.example.test/parse",
            pdf_parser_api_key="test-key",
        )
    )

    parsed = parser.parse(path=Path(__file__), original_filename="scan.pdf")

    assert len(requests) == 1
    assert str(requests[0].url) == "https://parser.example.test/parse"
    assert parsed.parser == "remote-docling"
    assert parsed.title == "Remote PDF"
    assert parsed.text == "Remote PDF\nParsed from remote service"
    assert "Parsed from remote service" in parsed.markdown
    assert parsed.pages == [ParsedPage(page_no=1, text="Parsed from remote service")]
    assert parsed.metadata["engine"] == "remote-ocr"
