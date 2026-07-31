from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session
from starlette import status

from app.core.errors import AppError
from app.models.source import Source
from app.models.task import Task
from app.services.operation_log_service import OperationLogService
from app.services.project_service import ProjectService


TASK_STATUS_PENDING = "pending"
TASK_STATUS_RUNNING = "running"
TASK_STATUS_SUCCESS = "success"
TASK_STATUS_FAILED = "failed"
TASK_STATUS_CANCELLED = "cancelled"

ACTIVE_TASK_STATUSES = {TASK_STATUS_PENDING, TASK_STATUS_RUNNING}
FINAL_TASK_STATUSES = {TASK_STATUS_SUCCESS, TASK_STATUS_FAILED, TASK_STATUS_CANCELLED}

TASK_TYPE_PARSE_SOURCE = "parse_source"
TASK_TYPE_INGEST_SOURCE = "ingest_source"
TASK_TYPE_GENERATE_WIKI = "generate_wiki"
TASK_TYPE_EXTRACT_IMAGES = "extract_images"
TASK_TYPE_BUILD_EMBEDDINGS = "build_embeddings"
TASK_TYPE_REBUILD_PROJECT_EMBEDDINGS = "rebuild_project_embeddings"
TASK_TYPE_DEEP_RESEARCH = "deep_research"
TASK_TYPE_INGEST_WIKI_PAGE = "ingest_wiki_page"

SUPPORTED_TASK_TYPES = {
    TASK_TYPE_PARSE_SOURCE,
    TASK_TYPE_INGEST_SOURCE,
    TASK_TYPE_GENERATE_WIKI,
    TASK_TYPE_EXTRACT_IMAGES,
    TASK_TYPE_BUILD_EMBEDDINGS,
    TASK_TYPE_REBUILD_PROJECT_EMBEDDINGS,
    TASK_TYPE_DEEP_RESEARCH,
    TASK_TYPE_INGEST_WIKI_PAGE,
}


class TaskService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.logs = OperationLogService(db)

    def create_task(
        self,
        *,
        project_id: str,
        task_type: str,
        source_id: str | None = None,
        payload: dict | None = None,
        message: str | None = "等待执行",
    ) -> Task:
        if task_type not in SUPPORTED_TASK_TYPES:
            raise AppError(
                code="UNSUPPORTED_TASK_TYPE",
                message="不支持的任务类型",
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"task_type": task_type, "supported": sorted(SUPPORTED_TASK_TYPES)},
            )

        ProjectService(self.db).get_project(project_id)
        if source_id is not None:
            source = self.db.get(Source, source_id)
            if source is None or source.project_id != project_id:
                raise AppError(
                    code="SOURCE_NOT_FOUND",
                    message="资料不存在",
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail={"source_id": source_id, "project_id": project_id},
                )

        task = Task(
            project_id=project_id,
            source_id=source_id,
            task_type=task_type,
            status=TASK_STATUS_PENDING,
            progress=0,
            message=message,
            payload=payload or {},
        )
        self.db.add(task)
        self.db.flush()
        self.logs.record(
            action="task.create",
            target_type="task",
            target_id=task.id,
            project_id=project_id,
            detail={"task_type": task.task_type, "source_id": task.source_id},
        )
        self.db.commit()
        self.db.refresh(task)
        return task

    def list_project_tasks(
        self,
        project_id: str,
        *,
        source_id: str | None = None,
        limit: int = 50,
    ) -> list[Task]:
        ProjectService(self.db).get_project(project_id)
        stmt = select(Task).where(Task.project_id == project_id)
        if source_id is not None:
            stmt = stmt.where(Task.source_id == source_id)
        stmt = stmt.order_by(Task.created_at.desc()).limit(limit)
        return list(self.db.scalars(stmt).all())

    def get_task(self, task_id: str) -> Task:
        task = self.db.get(Task, task_id)
        if task is None:
            raise AppError(
                code="TASK_NOT_FOUND",
                message="任务不存在",
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"task_id": task_id},
            )
        return task

    def cancel_task(self, task_id: str) -> Task:
        task = self.get_task(task_id)
        if task.status in FINAL_TASK_STATUSES:
            return task
        task.payload = mark_current_stage_terminal(
            task.payload,
            status_value="cancelled",
            message="已取消",
        )
        task.status = TASK_STATUS_CANCELLED
        task.progress = min(task.progress, 99)
        task.message = "已取消"
        self.logs.record(
            action="task.cancel",
            target_type="task",
            target_id=task.id,
            project_id=task.project_id,
            detail={"task_type": task.task_type},
        )
        self.db.commit()
        self.db.refresh(task)
        return task

    def mark_running(self, task_id: str, message: str | None = None) -> Task:
        task = self.get_task(task_id)
        if task.status == TASK_STATUS_CANCELLED:
            return task
        task.status = TASK_STATUS_RUNNING
        task.progress = max(task.progress, 1)
        task.message = message or task.message or "执行中"
        task.error_message = None
        self.db.commit()
        self.db.refresh(task)
        return task

    def update_progress(
        self,
        task_id: str,
        *,
        progress: int,
        message: str | None = None,
    ) -> Task:
        task = self.get_task(task_id)
        if task.status == TASK_STATUS_CANCELLED:
            return task
        task.status = TASK_STATUS_RUNNING
        task.progress = max(0, min(progress, 99))
        if message is not None:
            task.message = message
        self.db.commit()
        self.db.refresh(task)
        return task

    def update_stage(
        self,
        task_id: str,
        *,
        stage_id: str,
        status_value: str,
        message: str | None = None,
        progress: int | None = None,
        detail: dict | None = None,
    ) -> Task:
        task = self.get_task(task_id)
        if task.status == TASK_STATUS_CANCELLED:
            return task

        payload = dict(task.payload or {})
        timeline = list(payload.get("timeline") or [])
        updated_timeline: list[dict] = []
        now = datetime.now(timezone.utc).isoformat()
        found = False
        for stage in timeline:
            item = dict(stage)
            if item.get("id") == stage_id:
                found = True
                item["status"] = status_value
                if message is not None:
                    item["message"] = message
                if detail is not None:
                    item["detail"] = detail
                if status_value == "running" and not item.get("started_at"):
                    item["started_at"] = now
                if status_value in {"success", "failed", "cancelled", "skipped"}:
                    item["finished_at"] = now
            updated_timeline.append(item)

        if not found:
            item = {
                "id": stage_id,
                "label": stage_id,
                "status": status_value,
                "message": message,
                "detail": detail or {},
            }
            if status_value == "running":
                item["started_at"] = now
            if status_value in {"success", "failed", "cancelled", "skipped"}:
                item["finished_at"] = now
            updated_timeline.append(item)

        payload["timeline"] = updated_timeline
        payload["current_stage"] = stage_id
        task.payload = payload
        if progress is not None:
            task.progress = max(0, min(progress, 99))
        if message is not None:
            task.message = message
        task.status = TASK_STATUS_RUNNING
        self.db.commit()
        self.db.refresh(task)
        return task

    def mark_success(
        self,
        task_id: str,
        *,
        result: dict | None = None,
        message: str | None = "完成",
    ) -> Task:
        task = self.get_task(task_id)
        if task.status == TASK_STATUS_CANCELLED:
            return task
        task.status = TASK_STATUS_SUCCESS
        task.progress = 100
        task.message = message
        task.result = result or {}
        task.error_message = None
        self.logs.record(
            action="task.success",
            target_type="task",
            target_id=task.id,
            project_id=task.project_id,
            detail={"task_type": task.task_type, "source_id": task.source_id},
        )
        self.db.commit()
        self.db.refresh(task)
        return task

    def mark_failed(
        self,
        task_id: str,
        *,
        error_message: str,
        message: str | None = "失败",
    ) -> Task:
        task = self.get_task(task_id)
        if task.status == TASK_STATUS_CANCELLED:
            return task
        task.payload = mark_current_stage_terminal(
            task.payload,
            status_value="failed",
            message=error_message,
        )
        task.status = TASK_STATUS_FAILED
        task.progress = min(task.progress, 99)
        task.message = message
        task.error_message = error_message
        self.logs.record(
            action="task.failed",
            target_type="task",
            target_id=task.id,
            project_id=task.project_id,
            detail={
                "task_type": task.task_type,
                "source_id": task.source_id,
                "error_message": error_message,
            },
        )
        self.db.commit()
        self.db.refresh(task)
        return task

    def is_cancelled(self, task_id: str) -> bool:
        task = self.get_task(task_id)
        return task.status == TASK_STATUS_CANCELLED

    def count_active_tasks(self, project_id: str) -> int:
        return self.db.scalar(
            select(func.count())
            .select_from(Task)
            .where(Task.project_id == project_id, Task.status.in_(ACTIVE_TASK_STATUSES))
        ) or 0


def mark_current_stage_terminal(
    payload: dict | None,
    *,
    status_value: str,
    message: str,
) -> dict | None:
    if not payload:
        return payload
    next_payload = dict(payload)
    current_stage = next_payload.get("current_stage")
    timeline = next_payload.get("timeline")
    if not current_stage or not isinstance(timeline, list):
        return payload

    now = datetime.now(timezone.utc).isoformat()
    next_timeline: list[dict] = []
    for stage in timeline:
        item = dict(stage)
        if item.get("id") == current_stage and item.get("status") == "running":
            item["status"] = status_value
            item["message"] = message
            item["finished_at"] = now
        next_timeline.append(item)
    next_payload["timeline"] = next_timeline
    return next_payload
