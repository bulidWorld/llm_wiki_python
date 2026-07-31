from pathlib import Path
from typing import Any

import httpx
from starlette import status

from app.core.config import Settings, get_settings
from app.core.errors import AppError
from app.parsers.base import ParsedDocumentData, ParsedPage


class PdfParser:
    name = "remote-pdf"
    supported_types = {"pdf"}

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

    def parse(self, path: Path, original_filename: str) -> ParsedDocumentData:
        if not self.settings.pdf_parser_api_url:
            raise AppError(
                code="PDF_PARSER_NOT_CONFIGURED",
                message="PDF 解析接口未配置",
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"config": "PDF_PARSER_API_URL"},
            )

        payload = self._request_remote_parser(path, original_filename)
        return self._to_parsed_document(payload, original_filename)

    def _request_remote_parser(self, path: Path, original_filename: str) -> dict[str, Any]:
        headers = {}
        if self.settings.pdf_parser_api_key:
            headers["authorization"] = f"Bearer {self.settings.pdf_parser_api_key}"

        data = {
            "filename": original_filename,
        }
        try:
            with path.open("rb") as file_obj:
                files = {
                    "file": (
                        original_filename,
                        file_obj,
                        "application/pdf",
                    )
                }
                with httpx.Client(timeout=self.settings.pdf_parser_timeout_seconds) as client:
                    response = client.post(
                        str(self.settings.pdf_parser_api_url),
                        data=data,
                        files=files,
                        headers=headers,
                    )
                    response.raise_for_status()
                    payload = response.json()
        except httpx.HTTPStatusError as exc:
            raise AppError(
                code="PDF_PARSER_REMOTE_ERROR",
                message="PDF 解析接口返回错误",
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail={"status_code": exc.response.status_code, "body": exc.response.text[:1000]},
            ) from exc
        except (httpx.HTTPError, OSError) as exc:
            raise AppError(
                code="PDF_PARSER_REMOTE_ERROR",
                message="PDF 解析接口调用失败",
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail={"error": str(exc)},
            ) from exc
        except ValueError as exc:
            raise AppError(
                code="PDF_PARSER_INVALID_RESPONSE",
                message="PDF 解析接口响应不是有效 JSON",
                status_code=status.HTTP_502_BAD_GATEWAY,
            ) from exc

        if not isinstance(payload, dict):
            raise AppError(
                code="PDF_PARSER_INVALID_RESPONSE",
                message="PDF 解析接口响应格式不正确",
                status_code=status.HTTP_502_BAD_GATEWAY,
            )
        return payload

    def _to_parsed_document(
        self,
        payload: dict[str, Any],
        original_filename: str,
    ) -> ParsedDocumentData:
        title = _first_string(payload, "title", "document_title") or original_filename
        markdown = (
            _first_string(payload, "markdown", "markdown_content", "content_md", "content")
            or f"# {title}"
        )
        text = _first_string(payload, "text", "text_content", "plain_text")
        if text is None:
            text = markdown_to_plain_text(markdown)

        if not text.strip() and not markdown.strip():
            raise AppError(
                code="PDF_PARSER_EMPTY_RESULT",
                message="PDF 解析接口未返回可用文本",
                status_code=status.HTTP_502_BAD_GATEWAY,
            )

        pages = _parse_pages(payload.get("pages"))
        metadata = payload.get("metadata") if isinstance(payload.get("metadata"), dict) else {}
        parser_name = _first_string(payload, "parser", "parser_name") or self.name

        return ParsedDocumentData(
            title=title,
            text=text,
            markdown=markdown,
            pages=pages,
            metadata={
                **metadata,
                "original_filename": original_filename,
                "remote_pdf_parser_url": str(self.settings.pdf_parser_api_url),
            },
            parser=parser_name,
        )


def _first_string(payload: dict[str, Any], *keys: str) -> str | None:
    for key in keys:
        value = payload.get(key)
        if isinstance(value, str):
            return value.strip()
    return None


def _parse_pages(value: Any) -> list[ParsedPage]:
    if not isinstance(value, list):
        return []

    pages: list[ParsedPage] = []
    for index, item in enumerate(value, start=1):
        if isinstance(item, str):
            pages.append(ParsedPage(page_no=index, text=item))
            continue
        if not isinstance(item, dict):
            continue

        page_no = item.get("page_no", item.get("page", item.get("page_number", index)))
        text = item.get("text", item.get("content", ""))
        try:
            normalized_page_no = int(page_no)
        except (TypeError, ValueError):
            normalized_page_no = index
        pages.append(ParsedPage(page_no=normalized_page_no, text=str(text or "")))
    return pages


def markdown_to_plain_text(markdown: str) -> str:
    lines = []
    for raw_line in markdown.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        line = line.lstrip("#").strip()
        lines.append(line)
    return "\n".join(lines)
