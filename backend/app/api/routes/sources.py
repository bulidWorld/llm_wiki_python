from fastapi import APIRouter, BackgroundTasks, Depends, File, UploadFile
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.parsed_document import ParsedDocumentRead
from app.schemas.source import SourceRead, SourceUploadResponse
from app.schemas.task import TaskRead
from app.services.parse_service import ParseService
from app.services.source_service import SourceService
from app.services.task_service import TASK_TYPE_PARSE_SOURCE, TaskService
from app.workers.runner import run_task

router = APIRouter()


@router.post("/projects/{project_id}/sources/upload", response_model=SourceUploadResponse, status_code=201)
async def upload_source(
    project_id: str,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> SourceUploadResponse:
    result = await SourceService(db).upload_source(project_id, file)
    payload = SourceUploadResponse.model_validate(result.source)
    payload.duplicate_source_id = result.duplicate_source_id
    return payload


@router.get("/projects/{project_id}/sources", response_model=list[SourceRead])
def list_sources(project_id: str, db: Session = Depends(get_db)) -> list[SourceRead]:
    sources = SourceService(db).list_sources(project_id)
    return [SourceRead.model_validate(source) for source in sources]


@router.get("/sources/{source_id}", response_model=SourceRead)
def get_source(source_id: str, db: Session = Depends(get_db)) -> SourceRead:
    return SourceRead.model_validate(SourceService(db).get_source(source_id))


@router.post("/sources/{source_id}/parse", response_model=ParsedDocumentRead)
def parse_source(source_id: str, db: Session = Depends(get_db)) -> ParsedDocumentRead:
    return ParsedDocumentRead.model_validate(ParseService(db).parse_source(source_id))


@router.post("/sources/{source_id}/parse-task", response_model=TaskRead, status_code=202)
def create_parse_task(
    source_id: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
) -> TaskRead:
    source = SourceService(db).get_source(source_id)
    task = TaskService(db).create_task(
        project_id=source.project_id,
        source_id=source.id,
        task_type=TASK_TYPE_PARSE_SOURCE,
        payload={"source_id": source.id},
        message="等待解析",
    )
    background_tasks.add_task(run_task, task.id)
    return TaskRead.model_validate(task)


@router.get("/sources/{source_id}/parsed-document", response_model=ParsedDocumentRead)
def get_parsed_document(source_id: str, db: Session = Depends(get_db)) -> ParsedDocumentRead:
    return ParsedDocumentRead.model_validate(ParseService(db).get_parsed_document(source_id))


@router.delete("/sources/{source_id}", response_model=SourceRead)
def delete_source(source_id: str, db: Session = Depends(get_db)) -> SourceRead:
    return SourceRead.model_validate(SourceService(db).delete_source(source_id))
