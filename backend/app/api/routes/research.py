from fastapi import APIRouter, BackgroundTasks, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.research import ResearchTaskCreate, ResearchTaskRead
from app.schemas.task import TaskRead
from app.services.research_service import ResearchService
from app.services.task_service import TASK_TYPE_DEEP_RESEARCH, TaskService
from app.workers.runner import run_task

router = APIRouter()


@router.post("/projects/{project_id}/research-tasks", response_model=ResearchTaskRead, status_code=201)
def create_research_task(
    project_id: str,
    data: ResearchTaskCreate,
    db: Session = Depends(get_db),
) -> ResearchTaskRead:
    return ResearchTaskRead.model_validate(ResearchService(db).create_task(project_id, data))


@router.get("/projects/{project_id}/research-tasks", response_model=list[ResearchTaskRead])
def list_research_tasks(project_id: str, db: Session = Depends(get_db)) -> list[ResearchTaskRead]:
    tasks = ResearchService(db).list_tasks(project_id)
    return [ResearchTaskRead.model_validate(task) for task in tasks]


@router.get("/research-tasks/{research_task_id}", response_model=ResearchTaskRead)
def get_research_task(
    research_task_id: str,
    db: Session = Depends(get_db),
) -> ResearchTaskRead:
    return ResearchTaskRead.model_validate(ResearchService(db).get_task(research_task_id))


@router.post("/research-tasks/{research_task_id}/run", response_model=TaskRead, status_code=202)
def run_research_task(
    research_task_id: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
) -> TaskRead:
    research_task = ResearchService(db).get_task(research_task_id)
    task = TaskService(db).create_task(
        project_id=research_task.project_id,
        task_type=TASK_TYPE_DEEP_RESEARCH,
        payload={"research_task_id": research_task.id},
        message="等待研究",
    )
    ResearchService(db).attach_worker_task(research_task.id, task.id)
    background_tasks.add_task(run_task, task.id)
    return TaskRead.model_validate(task)
