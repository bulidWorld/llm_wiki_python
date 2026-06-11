from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.task import TaskRead
from app.services.task_service import TaskService

router = APIRouter()


@router.get("/projects/{project_id}/tasks", response_model=list[TaskRead])
def list_project_tasks(
    project_id: str,
    source_id: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
) -> list[TaskRead]:
    tasks = TaskService(db).list_project_tasks(project_id, source_id=source_id, limit=limit)
    return [TaskRead.model_validate(task) for task in tasks]


@router.get("/tasks/{task_id}", response_model=TaskRead)
def get_task(task_id: str, db: Session = Depends(get_db)) -> TaskRead:
    return TaskRead.model_validate(TaskService(db).get_task(task_id))


@router.post("/tasks/{task_id}/cancel", response_model=TaskRead)
def cancel_task(task_id: str, db: Session = Depends(get_db)) -> TaskRead:
    return TaskRead.model_validate(TaskService(db).cancel_task(task_id))
