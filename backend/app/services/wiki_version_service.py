from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.wiki_page import WikiPage
from app.models.wiki_page_version import WikiPageVersion
from app.services.operation_log_service import OperationLogService


class WikiVersionService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.logs = OperationLogService(db)

    def create_version(
        self,
        page: WikiPage,
        *,
        change_reason: str,
        created_by: str = "system",
    ) -> WikiPageVersion:
        version_number = self.next_version_number(page.id)
        version = WikiPageVersion(
            project_id=page.project_id,
            page_id=page.id,
            version_number=version_number,
            title=page.title,
            path=page.path,
            page_type=page.page_type,
            content_md=page.content_md,
            frontmatter=dict(page.frontmatter or {}),
            source_ids=list(page.source_ids or []),
            content_hash=page.content_hash,
            change_reason=change_reason,
            created_by=created_by,
        )
        self.db.add(version)
        self.db.flush()
        self.logs.record(
            action="wiki.version.create",
            target_type="wiki_page",
            target_id=page.id,
            project_id=page.project_id,
            detail={"version_number": version_number, "change_reason": change_reason},
        )
        return version

    def next_version_number(self, page_id: str) -> int:
        current = self.db.scalar(
            select(func.max(WikiPageVersion.version_number)).where(WikiPageVersion.page_id == page_id)
        )
        return (current or 0) + 1

    def list_versions(self, page_id: str) -> list[WikiPageVersion]:
        stmt = (
            select(WikiPageVersion)
            .where(WikiPageVersion.page_id == page_id)
            .order_by(WikiPageVersion.version_number.desc())
        )
        return list(self.db.scalars(stmt).all())
