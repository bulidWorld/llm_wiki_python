from fastapi import APIRouter, BackgroundTasks, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.task import TaskRead
from app.schemas.wiki import (
    WikiPageCreate,
    WikiPageRead,
    WikiPageTaskRead,
    WikiPageUpdate,
    WikiPageVersionRead,
)
from app.services.source_service import SourceService
from app.services.task_service import TASK_TYPE_GENERATE_WIKI, TaskService
from app.services.wiki_version_service import WikiVersionService
from app.services.wiki_service import WikiService
from app.workers.runner import run_task

router = APIRouter()


@router.get("/projects/{project_id}/wiki/pages", response_model=list[WikiPageRead])
def list_pages(project_id: str, db: Session = Depends(get_db)) -> list[WikiPageRead]:
    pages = WikiService(db).list_pages(project_id)
    return [WikiPageRead.model_validate(page) for page in pages]


@router.post("/projects/{project_id}/wiki/pages", response_model=WikiPageRead, status_code=201)
def create_page(
    project_id: str,
    data: WikiPageCreate,
    db: Session = Depends(get_db),
) -> WikiPageRead:
    return WikiPageRead.model_validate(WikiService(db).create_page(project_id, data))


@router.post(
    "/projects/{project_id}/wiki/pages/ingest-task",
    response_model=WikiPageTaskRead,
    status_code=202,
)
def create_page_ingest_task(
    project_id: str,
    data: WikiPageCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
) -> WikiPageTaskRead:
    page, task = WikiService(db).create_page_and_create_ingest_task(project_id, data)
    background_tasks.add_task(run_task, task.id)
    return WikiPageTaskRead(
        page=WikiPageRead.model_validate(page),
        task=TaskRead.model_validate(task),
    )


@router.get("/wiki/pages/{page_id}", response_model=WikiPageRead)
def get_page(page_id: str, db: Session = Depends(get_db)) -> WikiPageRead:
    return WikiPageRead.model_validate(WikiService(db).get_page(page_id))


@router.get("/wiki/pages/{page_id}/versions", response_model=list[WikiPageVersionRead])
def list_page_versions(page_id: str, db: Session = Depends(get_db)) -> list[WikiPageVersionRead]:
    WikiService(db).get_page(page_id)
    versions = WikiVersionService(db).list_versions(page_id)
    return [WikiPageVersionRead.model_validate(version) for version in versions]


@router.put("/wiki/pages/{page_id}", response_model=WikiPageRead)
def update_page(
    page_id: str,
    data: WikiPageUpdate,
    db: Session = Depends(get_db),
) -> WikiPageRead:
    return WikiPageRead.model_validate(WikiService(db).update_page(page_id, data))


@router.put("/wiki/pages/{page_id}/ingest-task", response_model=WikiPageTaskRead, status_code=202)
def update_page_ingest_task(
    page_id: str,
    data: WikiPageUpdate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
) -> WikiPageTaskRead:
    page, task = WikiService(db).update_page_and_create_ingest_task(page_id, data)
    background_tasks.add_task(run_task, task.id)
    return WikiPageTaskRead(
        page=WikiPageRead.model_validate(page),
        task=TaskRead.model_validate(task),
    )


@router.post("/wiki/pages/{page_id}/ingest-task", response_model=TaskRead, status_code=202)
def create_existing_page_ingest_task(
    page_id: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
) -> TaskRead:
    page = WikiService(db).get_page(page_id)
    task = WikiService(db).create_page_ingest_task(page)
    background_tasks.add_task(run_task, task.id)
    return TaskRead.model_validate(task)


@router.delete("/wiki/pages/{page_id}", response_model=WikiPageRead)
def delete_page(page_id: str, db: Session = Depends(get_db)) -> WikiPageRead:
    return WikiPageRead.model_validate(WikiService(db).delete_page(page_id))


@router.post("/sources/{source_id}/generate-source-page", response_model=WikiPageRead)
def generate_source_page(source_id: str, db: Session = Depends(get_db)) -> WikiPageRead:
    return WikiPageRead.model_validate(WikiService(db).generate_source_page(source_id))


@router.post("/sources/{source_id}/generate-source-page-task", response_model=TaskRead, status_code=202)
def create_generate_source_page_task(
    source_id: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
) -> TaskRead:
    source = SourceService(db).get_source(source_id)
    task = TaskService(db).create_task(
        project_id=source.project_id,
        source_id=source.id,
        task_type=TASK_TYPE_GENERATE_WIKI,
        payload={"source_id": source.id},
        message="等待生成 Wiki",
    )
    background_tasks.add_task(run_task, task.id)
    return TaskRead.model_validate(task)
