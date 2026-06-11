from sqlalchemy.orm import Session

from app.models.operation_log import OperationLog


class OperationLogService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def record(
        self,
        action: str,
        target_type: str | None = None,
        target_id: str | None = None,
        project_id: str | None = None,
        user_id: str | None = None,
        detail: dict | None = None,
    ) -> OperationLog:
        log = OperationLog(
            project_id=project_id,
            user_id=user_id,
            action=action,
            target_type=target_type,
            target_id=target_id,
            detail=detail or {},
        )
        self.db.add(log)
        return log

