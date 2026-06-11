from collections.abc import Callable
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.models.task import Task
from app.services.parse_service import ParseService
from app.services.embedding_index_service import EmbeddingIndexService
from app.services.task_service import (
    TASK_TYPE_BUILD_EMBEDDINGS,
    TASK_TYPE_EXTRACT_IMAGES,
    TASK_TYPE_GENERATE_WIKI,
    TASK_TYPE_INGEST_SOURCE,
    TASK_TYPE_PARSE_SOURCE,
    TASK_TYPE_REBUILD_PROJECT_EMBEDDINGS,
    TaskService,
)
from app.services.wiki_service import WikiService


class TaskCancelled(Exception):
    pass


@dataclass
class TaskContext:
    db: Session
    task: Task

    @property
    def service(self) -> TaskService:
        return TaskService(self.db)

    def progress(self, value: int, message: str | None = None) -> None:
        self.service.update_progress(self.task.id, progress=value, message=message)
        self.db.refresh(self.task)
        self.raise_if_cancelled()

    def raise_if_cancelled(self) -> None:
        if self.service.is_cancelled(self.task.id):
            raise TaskCancelled()


TaskHandler = Callable[[TaskContext, dict], dict | None]


class TaskRegistry:
    def __init__(self) -> None:
        self._handlers: dict[str, TaskHandler] = {}

    def register(self, task_type: str, handler: TaskHandler) -> None:
        self._handlers[task_type] = handler

    def get(self, task_type: str) -> TaskHandler:
        try:
            return self._handlers[task_type]
        except KeyError as exc:
            raise ValueError(f"Unsupported task type: {task_type}") from exc


registry = TaskRegistry()


def parse_source_handler(context: TaskContext, payload: dict) -> dict:
    source_id = context.task.source_id or payload.get("source_id")
    if not source_id:
        raise ValueError("parse_source task requires source_id")

    context.progress(10, "准备解析资料")
    document = ParseService(context.db).parse_source(source_id)
    context.progress(90, "解析结果已保存")
    return {"source_id": source_id, "parsed_document_id": document.id}


def generate_wiki_handler(context: TaskContext, payload: dict) -> dict:
    source_id = context.task.source_id or payload.get("source_id")
    if not source_id:
        raise ValueError("generate_wiki task requires source_id")

    context.progress(10, "准备生成 Wiki 页面")
    page = WikiService(context.db).generate_source_page(source_id)
    context.progress(90, "Wiki 页面已保存")
    return {"source_id": source_id, "wiki_page_id": page.id, "path": page.path}


def build_embeddings_handler(context: TaskContext, payload: dict) -> dict:
    page_id = payload.get("page_id")
    if not page_id:
        raise ValueError("build_embeddings task requires page_id")

    context.progress(10, "准备重建页面索引")
    count = EmbeddingIndexService(context.db).rebuild_page(page_id)
    context.progress(90, "页面索引已保存")
    return {"page_id": page_id, "chunks_indexed": count}


def rebuild_project_embeddings_handler(context: TaskContext, payload: dict) -> dict:
    project_id = payload.get("project_id") or context.task.project_id
    if not project_id:
        raise ValueError("rebuild_project_embeddings task requires project_id")

    context.progress(5, "准备重建项目索引")
    chunks_indexed, pages_indexed = EmbeddingIndexService(context.db).rebuild_project(project_id)
    context.progress(90, "项目索引已保存")
    return {
        "project_id": project_id,
        "chunks_indexed": chunks_indexed,
        "pages_indexed": pages_indexed,
    }


def ingest_source_handler(context: TaskContext, payload: dict) -> dict:
    source_id = context.task.source_id or payload.get("source_id")
    context.progress(100, "当前版本暂无额外摄入步骤")
    return {"source_id": source_id, "skipped": True}


def extract_images_handler(context: TaskContext, payload: dict) -> dict:
    source_id = context.task.source_id or payload.get("source_id")
    context.progress(100, "当前版本暂无图片提取步骤")
    return {"source_id": source_id, "images": []}


registry.register(TASK_TYPE_PARSE_SOURCE, parse_source_handler)
registry.register(TASK_TYPE_GENERATE_WIKI, generate_wiki_handler)
registry.register(TASK_TYPE_INGEST_SOURCE, ingest_source_handler)
registry.register(TASK_TYPE_EXTRACT_IMAGES, extract_images_handler)
registry.register(TASK_TYPE_BUILD_EMBEDDINGS, build_embeddings_handler)
registry.register(TASK_TYPE_REBUILD_PROJECT_EMBEDDINGS, rebuild_project_embeddings_handler)
