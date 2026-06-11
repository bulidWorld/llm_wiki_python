from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette import status

from app.core.errors import AppError
from app.models.review_item import ReviewItem
from app.models.source import Source
from app.models.wiki_page import WikiPage
from app.schemas.review import ReviewItemAction, ReviewItemCreate
from app.services.operation_log_service import OperationLogService
from app.services.project_service import ProjectService


ACTION_TO_STATUS = {
    "accept": "accepted",
    "reject": "rejected",
    "fix": "fixed",
    "ignore": "ignored",
    "merge": "merged",
}


class ReviewService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.logs = OperationLogService(db)

    def create_item(self, project_id: str, data: ReviewItemCreate) -> ReviewItem:
        ProjectService(self.db).get_project(project_id)
        self._validate_refs(project_id, data.page_id, data.source_id)
        item = ReviewItem(
            project_id=project_id,
            page_id=data.page_id,
            source_id=data.source_id,
            item_type=data.item_type,
            title=data.title,
            description=data.description,
            severity=data.severity,
            status="open",
            suggestion=data.suggestion or {},
        )
        self.db.add(item)
        self.db.flush()
        self.logs.record(
            action="review.create",
            target_type="review_item",
            target_id=item.id,
            project_id=project_id,
            detail={"item_type": item.item_type, "severity": item.severity},
        )
        self.db.commit()
        self.db.refresh(item)
        return item

    def list_items(
        self,
        project_id: str,
        *,
        item_type: str | None = None,
        severity: str | None = None,
        item_status: str | None = None,
    ) -> list[ReviewItem]:
        ProjectService(self.db).get_project(project_id)
        stmt = select(ReviewItem).where(ReviewItem.project_id == project_id)
        if item_type:
            stmt = stmt.where(ReviewItem.item_type == item_type)
        if severity:
            stmt = stmt.where(ReviewItem.severity == severity)
        if item_status:
            stmt = stmt.where(ReviewItem.status == item_status)
        stmt = stmt.order_by(
            ReviewItem.status.asc(),
            ReviewItem.severity.desc(),
            ReviewItem.updated_at.desc(),
        )
        return list(self.db.scalars(stmt).all())

    def get_item(self, item_id: str) -> ReviewItem:
        item = self.db.get(ReviewItem, item_id)
        if item is None:
            raise AppError(
                code="REVIEW_ITEM_NOT_FOUND",
                message="审核项不存在",
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"item_id": item_id},
            )
        return item

    def apply_action(self, item_id: str, data: ReviewItemAction) -> ReviewItem:
        item = self.get_item(item_id)
        next_status = ACTION_TO_STATUS[data.action]
        item.status = next_status
        suggestion = dict(item.suggestion or {})
        suggestion["last_action"] = {
            "action": data.action,
            "comment": data.comment,
        }
        item.suggestion = suggestion
        self.logs.record(
            action=f"review.{data.action}",
            target_type="review_item",
            target_id=item.id,
            project_id=item.project_id,
            detail={"status": next_status, "comment": data.comment},
        )
        self.db.commit()
        self.db.refresh(item)
        return item

    def _validate_refs(
        self,
        project_id: str,
        page_id: str | None,
        source_id: str | None,
    ) -> None:
        if page_id is not None:
            page = self.db.get(WikiPage, page_id)
            if page is None or page.project_id != project_id:
                raise AppError(
                    code="WIKI_PAGE_NOT_FOUND",
                    message="Wiki 页面不存在",
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail={"page_id": page_id, "project_id": project_id},
                )
        if source_id is not None:
            source = self.db.get(Source, source_id)
            if source is None or source.project_id != project_id:
                raise AppError(
                    code="SOURCE_NOT_FOUND",
                    message="资料不存在",
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail={"source_id": source_id, "project_id": project_id},
                )
