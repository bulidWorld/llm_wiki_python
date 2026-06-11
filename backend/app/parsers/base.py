from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol


@dataclass
class ParsedPage:
    page_no: int
    text: str


@dataclass
class ParsedTable:
    index: int
    markdown: str
    metadata: dict = field(default_factory=dict)


@dataclass
class ParsedImage:
    index: int
    file_path: str | None = None
    metadata: dict = field(default_factory=dict)


@dataclass
class ParsedDocumentData:
    title: str | None
    text: str
    markdown: str
    pages: list[ParsedPage] = field(default_factory=list)
    tables: list[ParsedTable] = field(default_factory=list)
    images: list[ParsedImage] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)
    parser: str | None = None


class DocumentParser(Protocol):
    name: str
    supported_types: set[str]

    def parse(self, path: Path, original_filename: str) -> ParsedDocumentData:
        raise NotImplementedError

