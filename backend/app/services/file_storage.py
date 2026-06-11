from pathlib import Path


class FileStorage:
    def __init__(self, root: Path) -> None:
        self.root = root

    def raw_source_path(self, project_id: str, source_id: str, extension: str) -> Path:
        safe_extension = extension if extension.startswith(".") else f".{extension}"
        return self.root / "raw" / project_id / f"{source_id}{safe_extension.lower()}"

    def ensure_parent(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)

