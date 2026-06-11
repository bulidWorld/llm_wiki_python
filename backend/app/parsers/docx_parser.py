from pathlib import Path

from docx import Document

from app.parsers.base import ParsedDocumentData, ParsedTable


class DocxParser:
    name = "python-docx"
    supported_types = {"docx"}

    def parse(self, path: Path, original_filename: str) -> ParsedDocumentData:
        document = Document(path)
        paragraphs = [paragraph.text.strip() for paragraph in document.paragraphs if paragraph.text.strip()]
        tables: list[ParsedTable] = []
        for index, table in enumerate(document.tables):
            rows = [[cell.text.strip() for cell in row.cells] for row in table.rows]
            markdown = rows_to_markdown(rows)
            if markdown:
                tables.append(ParsedTable(index=index, markdown=markdown))

        text = "\n\n".join(paragraphs)
        table_md = "\n\n".join(table.markdown for table in tables)
        markdown = "\n\n".join(part for part in [f"# {original_filename}", text, table_md] if part)
        return ParsedDocumentData(
            title=original_filename,
            text="\n\n".join(part for part in [text, table_md] if part),
            markdown=markdown,
            tables=tables,
            metadata={"paragraph_count": len(paragraphs), "table_count": len(tables)},
            parser=self.name,
        )


def rows_to_markdown(rows: list[list[str]]) -> str:
    if not rows:
        return ""
    width = max(len(row) for row in rows)
    normalized = [row + [""] * (width - len(row)) for row in rows]
    header = normalized[0]
    separator = ["---"] * width
    body = normalized[1:]
    markdown_rows = [header, separator, *body]
    return "\n".join("| " + " | ".join(row) + " |" for row in markdown_rows)

