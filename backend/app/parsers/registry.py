from pathlib import Path

from app.core.errors import AppError
from app.parsers.base import ParsedDocumentData
from app.parsers.docx_parser import DocxParser
from app.parsers.html_parser import HtmlParser
from app.parsers.image_parser import ImageParser
from app.parsers.pdf_parser import PdfParser
from app.parsers.text_parser import TextParser
from app.parsers.xlsx_parser import XlsxParser


class ParserRegistry:
    def __init__(self) -> None:
        self.parsers = [
            TextParser(),
            HtmlParser(),
            DocxParser(),
            XlsxParser(),
            PdfParser(),
            ImageParser(),
        ]

    def parse(self, file_type: str, path: Path, original_filename: str) -> ParsedDocumentData:
        normalized = file_type.lower().lstrip(".")
        for parser in self.parsers:
            if normalized in parser.supported_types:
                return parser.parse(path, original_filename)
        raise AppError(
            code="PARSER_NOT_FOUND",
            message="没有可用的解析器",
            detail={"file_type": file_type},
        )

