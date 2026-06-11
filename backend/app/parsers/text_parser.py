from pathlib import Path

from app.parsers.base import ParsedDocumentData


class TextParser:
    name = "text"
    supported_types = {"txt", "md"}

    def parse(self, path: Path, original_filename: str) -> ParsedDocumentData:
        content = path.read_text(encoding="utf-8", errors="replace")
        title = original_filename
        return ParsedDocumentData(
            title=title,
            text=content,
            markdown=content if path.suffix.lower() == ".md" else f"```text\n{content}\n```",
            metadata={"original_filename": original_filename},
            parser=self.name,
        )

