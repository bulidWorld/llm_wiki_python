import re
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.wiki_page import WikiPage
from app.services.chunk_service import normalize_markdown


SUMMARY_MAX_CHARS = 700


class WikiSummaryService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def summarize_page(self, page: WikiPage) -> str:
        return summarize_markdown(page.content_md, title=page.title)

    def apply_page_summary(self, page: WikiPage) -> str:
        summary = self.summarize_page(page)
        self.apply_summary(page, summary)
        return summary

    def apply_summary(self, page: WikiPage, summary: str) -> None:
        frontmatter = dict(page.frontmatter or {})
        frontmatter["summary"] = summary
        frontmatter["summary_source"] = "local-extractive"
        frontmatter["summary_updated_at"] = datetime.now(timezone.utc).isoformat()
        page.frontmatter = frontmatter


def summarize_markdown(markdown: str, *, title: str, max_chars: int = SUMMARY_MAX_CHARS) -> str:
    plain_text = markdown_to_plain_text(normalize_markdown(markdown))
    if not plain_text:
        return "暂无可摘要内容。"
    if len(plain_text) <= max_chars:
        return plain_text

    pieces = split_summary_units(plain_text)
    selected: list[str] = []
    total = 0
    title_lower = title.strip().lower()

    for piece in pieces:
        normalized = piece.strip()
        if not normalized:
            continue
        if title_lower and normalized.lower() == title_lower:
            continue
        next_total = total + len(normalized) + (1 if selected else 0)
        if selected and next_total > max_chars:
            break
        selected.append(normalized)
        total = next_total
        if total >= max_chars * 0.82:
            break

    summary = " ".join(selected).strip() or plain_text[:max_chars].strip()
    if len(summary) > max_chars:
        summary = f"{summary[: max_chars - 1].rstrip()}..."
    return summary


def markdown_to_plain_text(markdown: str) -> str:
    text = re.sub(r"^#{1,6}\s+", "", markdown, flags=re.MULTILINE)
    text = re.sub(r"^\s*[-*+]\s+", "", text, flags=re.MULTILINE)
    text = re.sub(r"^\s*\d+\.\s+", "", text, flags=re.MULTILINE)
    text = re.sub(r"`([^`]+)`", r"\1", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def split_summary_units(text: str) -> list[str]:
    units = re.split(r"(?<=[。！？.!?])\s+|\n+", text)
    if len(units) <= 1:
        units = re.split(r"(?<=[。！？.!?])", text)
    return [unit.strip() for unit in units if unit.strip()]
