from pathlib import Path

from app.parsers.base import ParsedDocumentData


class ImageParser:
    name = "image-placeholder"
    supported_types = {"png", "jpg", "jpeg"}

    def parse(self, path: Path, original_filename: str) -> ParsedDocumentData:
        caption = f"图片资料：{original_filename}"
        return ParsedDocumentData(
            title=original_filename,
            text=caption,
            markdown=f"# {original_filename}\n\n{caption}",
            metadata={"original_filename": original_filename, "image_path": str(path)},
            parser=self.name,
        )

