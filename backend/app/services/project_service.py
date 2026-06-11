from sqlalchemy import func, select
from sqlalchemy.orm import Session
from starlette import status

from app.core.errors import AppError
from app.models.project import Project
from app.models.source import Source
from app.models.task import Task
from app.models.wiki_page import WikiPage
from app.schemas.project import ProjectCreate, ProjectStats, ProjectUpdate
from app.services.operation_log_service import OperationLogService


class ProjectService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.logs = OperationLogService(db)

    def list_projects(self) -> list[Project]:
        stmt = select(Project).order_by(Project.created_at.desc())
        return list(self.db.scalars(stmt).all())

    def get_project(self, project_id: str) -> Project:
        project = self.db.get(Project, project_id)
        if project is None:
            raise AppError(
                code="PROJECT_NOT_FOUND",
                message="项目不存在",
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"project_id": project_id},
            )
        return project

    def create_project(self, data: ProjectCreate) -> Project:
        project = Project(
            name=data.name,
            description=data.description,
            purpose=data.purpose,
            schema_text=data.schema_text,
        )
        self.db.add(project)
        self.db.flush()
        self.logs.record(
            action="project.create",
            target_type="project",
            target_id=project.id,
            project_id=project.id,
            detail={"name": project.name},
        )
        self.db.commit()
        self.db.refresh(project)
        return project

    def update_project(self, project_id: str, data: ProjectUpdate) -> Project:
        project = self.get_project(project_id)
        update_data = data.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(project, key, value)
        self.logs.record(
            action="project.update",
            target_type="project",
            target_id=project.id,
            project_id=project.id,
            detail={"fields": sorted(update_data.keys())},
        )
        self.db.commit()
        self.db.refresh(project)
        return project

    def stats_for_project(self, project_id: str) -> ProjectStats:
        self.get_project(project_id)
        sources_count = self.db.scalar(
            select(func.count())
            .select_from(Source)
            .where(Source.project_id == project_id, Source.status != "deleted")
        )
        wiki_pages_count = self.db.scalar(
            select(func.count()).select_from(WikiPage).where(WikiPage.project_id == project_id)
        )
        running_tasks_count = self.db.scalar(
            select(func.count())
            .select_from(Task)
            .where(Task.project_id == project_id, Task.status.in_(("pending", "running")))
        )
        return ProjectStats(
            sources_count=sources_count or 0,
            wiki_pages_count=wiki_pages_count or 0,
            running_tasks_count=running_tasks_count or 0,
        )
