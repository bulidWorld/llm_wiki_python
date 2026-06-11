from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.project import ProjectCreate, ProjectRead, ProjectUpdate
from app.services.project_service import ProjectService

router = APIRouter()


def serialize_project(project, stats=None) -> ProjectRead:
    payload = ProjectRead.model_validate(project)
    if stats is not None:
        payload.stats = stats
    return payload


@router.post("", response_model=ProjectRead, status_code=201)
def create_project(data: ProjectCreate, db: Session = Depends(get_db)) -> ProjectRead:
    project = ProjectService(db).create_project(data)
    return serialize_project(project)


@router.get("", response_model=list[ProjectRead])
def list_projects(db: Session = Depends(get_db)) -> list[ProjectRead]:
    service = ProjectService(db)
    return [
        serialize_project(project, service.stats_for_project(project.id))
        for project in service.list_projects()
    ]


@router.get("/{project_id}", response_model=ProjectRead)
def get_project(project_id: str, db: Session = Depends(get_db)) -> ProjectRead:
    service = ProjectService(db)
    project = service.get_project(project_id)
    return serialize_project(project, service.stats_for_project(project_id))


@router.put("/{project_id}", response_model=ProjectRead)
def update_project(
    project_id: str, data: ProjectUpdate, db: Session = Depends(get_db)
) -> ProjectRead:
    service = ProjectService(db)
    project = service.update_project(project_id, data)
    return serialize_project(project, service.stats_for_project(project_id))
