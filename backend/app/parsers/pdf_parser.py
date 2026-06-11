from pathlib import Path

import fitz

from app.parsers.base import ParsedDocumentData, ParsedPage


class PdfParser:
    name = "pymupdf"
    supported_types = {"pdf"}

    def parse(self, path: Path, original_filename: str) -> ParsedDocumentData:
        pages: list[ParsedPage] = []
        markdown_parts = [f"# {original_filename}"]
        with fitz.open(path) as document:
            metadata = dict(document.metadata or {})
            title = metadata.get("title") or original_filename
            for page_index, page in enumerate(document, start=1):
                text = page.get_text("text").strip()
                pages.append(ParsedPage(page_no=page_index, text=text))
                if text:
                    markdown_parts.append(f"## Page {page_index}\n\n{text}")

        text_content = "\n\n".join(page.text for page in pages if page.text)
        return ParsedDocumentData(
            title=title,
            text=text_content,
            markdown="\n\n".join(markdown_parts),
            pages=pages,
            metadata={"page_count": len(pages), "original_filename": original_filename},
            parser=self.name,
        )

