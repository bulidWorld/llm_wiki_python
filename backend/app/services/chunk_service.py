from dataclasses import dataclass
import re

from app.models.wiki_page import WikiPage


MAX_CHUNK_CHARS = 1600
CHUNK_OVERLAP_CHARS = 160


@dataclass(frozen=True)
class WikiChunk:
    chunk_index: int
    title: str
    text: str
    metadata: dict


class ChunkService:
    def chunk_page(self, page: WikiPage) -> list[WikiChunk]:
        text = normalize_markdown(page.content_md)
        summary = page.frontmatter.get("summary") if isinstance(page.frontmatter, dict) else None
        if not text and not summary:
            return []

        chunks: list[WikiChunk] = []
        if isinstance(summary, str) and summary.strip():
            chunks.append(
                WikiChunk(
                    chunk_index=0,
                    title=f"{page.title} 摘要",
                    text=summary.strip(),
                    metadata={
                        "page_id": page.id,
                        "path": page.path,
                        "title": page.title,
                        "section_title": "摘要",
                        "page_type": page.page_type,
                        "source_ids": page.source_ids or [],
                        "chunk_kind": "summary",
                    },
                )
            )

        sections = split_by_heading(text)
        for section_title, section_text in sections:
            for piece in split_long_text(section_text):
                stripped = piece.strip()
                if not stripped:
                    continue
                chunks.append(
                    WikiChunk(
                        chunk_index=len(chunks),
                        title=section_title or page.title,
                        text=stripped,
                        metadata={
                            "page_id": page.id,
                            "path": page.path,
                            "title": page.title,
                            "section_title": section_title or page.title,
                            "page_type": page.page_type,
                            "source_ids": page.source_ids or [],
                            "chunk_kind": "content",
                        },
                    )
                )
        return chunks


def normalize_markdown(markdown: str) -> str:
    without_fences = re.sub(r"```.*?```", "", markdown, flags=re.DOTALL)
    without_images = re.sub(r"!\[[^\]]*]\([^)]*\)", "", without_fences)
    without_links = re.sub(r"\[([^\]]+)]\([^)]*\)", r"\1", without_images)
    without_frontmatter = re.sub(r"\A---\s*\n.*?\n---\s*", "", without_links, flags=re.DOTALL)
    return re.sub(r"\n{3,}", "\n\n", without_frontmatter).strip()


def split_by_heading(text: str) -> list[tuple[str | None, str]]:
    heading_pattern = re.compile(r"^(#{1,6})\s+(.+?)\s*$", flags=re.MULTILINE)
    matches = list(heading_pattern.finditer(text))
    if not matches:
        return [(None, text)]

    sections: list[tuple[str | None, str]] = []
    intro = text[: matches[0].start()].strip()
    if intro:
        sections.append((None, intro))

    for index, match in enumerate(matches):
        start = match.start()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        title = match.group(2).strip()
        sections.append((title, text[start:end].strip()))
    return sections


def split_long_text(text: str) -> list[str]:
    if len(text) <= MAX_CHUNK_CHARS:
        return [text]

    paragraphs = re.split(r"\n\s*\n", text)
    pieces: list[str] = []
    current = ""

    for paragraph in paragraphs:
        paragraph = paragraph.strip()
        if not paragraph:
            continue
        if len(paragraph) > MAX_CHUNK_CHARS:
            if current:
                pieces.append(current)
                current = ""
            pieces.extend(split_by_window(paragraph))
            continue
        candidate = f"{current}\n\n{paragraph}".strip() if current else paragraph
        if len(candidate) <= MAX_CHUNK_CHARS:
            current = candidate
        else:
            if current:
                pieces.append(current)
            current = paragraph

    if current:
        pieces.append(current)
    return pieces


def split_by_window(text: str) -> list[str]:
    pieces: list[str] = []
    start = 0
    while start < len(text):
        end = min(start + MAX_CHUNK_CHARS, len(text))
        pieces.append(text[start:end])
        if end == len(text):
            break
        start = max(end - CHUNK_OVERLAP_CHARS, start + 1)
    return pieces
