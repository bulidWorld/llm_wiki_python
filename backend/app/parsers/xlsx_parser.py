from pathlib import Path

from openpyxl import load_workbook

from app.parsers.base import ParsedDocumentData, ParsedTable
from app.parsers.docx_parser import rows_to_markdown


class XlsxParser:
    name = "openpyxl"
    supported_types = {"xlsx"}

    def parse(self, path: Path, original_filename: str) -> ParsedDocumentData:
        workbook = load_workbook(path, data_only=True, read_only=True)
        tables: list[ParsedTable] = []
        markdown_parts: list[str] = [f"# {original_filename}"]
        text_parts: list[str] = []

        for index, sheet in enumerate(workbook.worksheets):
            rows: list[list[str]] = []
            for row in sheet.iter_rows(values_only=True):
                values = ["" if value is None else str(value) for value in row]
                if any(value.strip() for value in values):
                    rows.append(values)
            markdown = rows_to_markdown(rows)
            if markdown:
                tables.append(
                    ParsedTable(index=index, markdown=markdown, metadata={"sheet_name": sheet.title})
                )
                markdown_parts.append(f"## {sheet.title}\n\n{markdown}")
                text_parts.append(f"{sheet.title}\n" + "\n".join("\t".join(row) for row in rows))

        workbook.close()
        return ParsedDocumentData(
            title=original_filename,
            text="\n\n".join(text_parts),
            markdown="\n\n".join(markdown_parts),
            tables=tables,
            metadata={"sheet_count": len(workbook.sheetnames), "table_count": len(tables)},
            parser=self.name,
        )

