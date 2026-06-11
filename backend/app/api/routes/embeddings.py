from fastapi import APIRouter, BackgroundTasks, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.embedding import EmbeddingChunkRead, EmbeddingRebuildResult
from app.schemas.task import TaskRead
from app.services.embedding_index_service import EmbeddingIndexService
from app.services.task_service import (
    TASK_TYPE_BUILD_EMBEDDINGS,
    TASK_TYPE_REBUILD_PROJECT_EMBEDDINGS,
    TaskService,
)
from app.services.vector_store import VectorStore
from app.services.wiki_service import WikiService
from app.workers.runner import run_task

router = APIRouter()


@router.post("/wiki/pages/{page_id}/embeddings/rebuild", response_model=EmbeddingRebuildResult)
def rebuild_page_embeddings(page_id: str, db: Session = Depends(get_db)) -> EmbeddingRebuildResult:
    page = WikiService(db).get_page(page_id)
    count = EmbeddingIndexService(db).rebuild_page(page_id)
    return EmbeddingRebuildResult(
        project_id=page.project_id,
        page_id=page_id,
        chunks_indexed=count,
        pages_indexed=1 if count else 0,
    )


@router.post(
    "/wiki/pages/{page_id}/embeddings/rebuild-task",
    response_model=TaskRead,
    status_code=202,
)
def create_rebuild_page_embeddings_task(
    page_id: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
) -> TaskRead:
    page = WikiService(db).get_page(page_id)
    task = TaskService(db).create_task(
        project_id=page.project_id,
        task_type=TASK_TYPE_BUILD_EMBEDDINGS,
        payload={"page_id": page.id},
        message="等待重建页面索引",
    )
    background_tasks.add_task(run_task, task.id)
    return TaskRead.model_validate(task)


@router.get("/wiki/pages/{page_id}/embeddings", response_model=list[EmbeddingChunkRead])
def list_page_embeddings(page_id: str, db: Session = Depends(get_db)) -> list[EmbeddingChunkRead]:
    WikiService(db).get_page(page_id)
    chunks = VectorStore(db).list_page_embeddings(page_id)
    return [EmbeddingChunkRead.model_validate(chunk) for chunk in chunks]


@router.post("/projects/{project_id}/embeddings/rebuild", response_model=EmbeddingRebuildResult)
def rebuild_project_embeddings(
    project_id: str,
    db: Session = Depends(get_db),
) -> EmbeddingRebuildResult:
    chunks_indexed, pages_indexed = EmbeddingIndexService(db).rebuild_project(project_id)
    return EmbeddingRebuildResult(
        project_id=project_id,
        chunks_indexed=chunks_indexed,
        pages_indexed=pages_indexed,
    )


@router.post(
    "/projects/{project_id}/embeddings/rebuild-task",
    response_model=TaskRead,
    status_code=202,
)
def create_rebuild_project_embeddings_task(
    project_id: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
) -> TaskRead:
    task = TaskService(db).create_task(
        project_id=project_id,
        task_type=TASK_TYPE_REBUILD_PROJECT_EMBEDDINGS,
        payload={"project_id": project_id},
        message="等待重建项目索引",
    )
    background_tasks.add_task(run_task, task.id)
    return TaskRead.model_validate(task)
