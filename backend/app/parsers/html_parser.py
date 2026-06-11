from pathlib import Path

from bs4 import BeautifulSoup

from app.parsers.base import ParsedDocumentData


class HtmlParser:
    name = "html"
    supported_types = {"html"}

    def parse(self, path: Path, original_filename: str) -> ParsedDocumentData:
        raw = path.read_text(encoding="utf-8", errors="replace")
        soup = BeautifulSoup(raw, "html.parser")
        for element in soup(["script", "style", "noscript"]):
            element.decompose()
        title = soup.title.string.strip() if soup.title and soup.title.string else original_filename
        text = soup.get_text("\n")
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        cleaned = "\n".join(lines)
        markdown = f"# {title}\n\n{cleaned}" if cleaned else f"# {title}"
        return ParsedDocumentData(
            title=title,
            text=cleaned,
            markdown=markdown,
            metadata={"original_filename": original_filename},
            parser=self.name,
        )

