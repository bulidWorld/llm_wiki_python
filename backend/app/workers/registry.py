from collections.abc import Callable
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.models.task import Task
from app.services.parse_service import ParseService
from app.services.embedding_index_service import EmbeddingIndexService
from app.services.research_service import ResearchService
from app.services.task_service import (
    TASK_TYPE_BUILD_EMBEDDINGS,
    TASK_TYPE_DEEP_RESEARCH,
    TASK_TYPE_EXTRACT_IMAGES,
    TASK_TYPE_GENERATE_WIKI,
    TASK_TYPE_INGEST_SOURCE,
    TASK_TYPE_INGEST_WIKI_PAGE,
    TASK_TYPE_PARSE_SOURCE,
    TASK_TYPE_REBUILD_PROJECT_EMBEDDINGS,
    TaskService,
)
from app.services.wiki_service import WikiService
from app.services.wiki_summary_service import WikiSummaryService
from app.services.graph_builder import GraphBuilder
from app.services.wiki_quality_service import WikiQualityService
from app.services.wiki_version_service import WikiVersionService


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

    def stage(
        self,
        stage_id: str,
        status_value: str,
        *,
        progress: int | None = None,
        message: str | None = None,
        detail: dict | None = None,
    ) -> None:
        self.service.update_stage(
            self.task.id,
            stage_id=stage_id,
            status_value=status_value,
            progress=progress,
            message=message,
            detail=detail,
        )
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


def deep_research_handler(context: TaskContext, payload: dict) -> dict:
    research_task_id = payload.get("research_task_id")
    if not research_task_id:
        raise ValueError("deep_research task requires research_task_id")

    return ResearchService(context.db).run_task(research_task_id, progress=context.progress)


def ingest_wiki_page_handler(context: TaskContext, payload: dict) -> dict:
    page_id = payload.get("page_id")
    if not page_id:
        raise ValueError("ingest_wiki_page task requires page_id")

    context.stage("load_page", "running", progress=5, message="读取 Wiki 页面")
    page = WikiService(context.db).get_page(page_id)
    context.stage(
        "load_page",
        "success",
        progress=15,
        message="页面读取完成",
        detail={"title": page.title, "path": page.path},
    )

    context.stage("summarize", "running", progress=25, message="生成页面摘要")
    summary_service = WikiSummaryService(context.db)
    summary = summary_service.summarize_page(page)
    context.stage(
        "summarize",
        "success",
        progress=45,
        message="摘要已生成",
        detail={"summary": summary},
    )

    context.stage("save_metadata", "running", progress=55, message="保存摘要元信息")
    summary_service.apply_summary(page, summary)
    context.db.commit()
    context.db.refresh(page)
    context.stage("save_metadata", "success", progress=65, message="摘要元信息已保存")

    context.stage("create_version", "running", progress=68, message="记录页面版本")
    version = WikiVersionService(context.db).create_version(
        page,
        change_reason="wiki_ingest",
        created_by="system",
    )
    context.db.commit()
    context.stage(
        "create_version",
        "success",
        progress=72,
        message=f"页面版本 v{version.version_number} 已记录",
        detail={"version_number": version.version_number},
    )

    context.stage("quality_check", "running", progress=76, message="执行页面质量检查")
    review_items = WikiQualityService(context.db).inspect_page(page)
    context.stage(
        "quality_check",
        "success",
        progress=80,
        message=f"质量检查完成，发现 {len(review_items)} 项",
        detail={"review_item_ids": [item.id for item in review_items]},
    )

    context.stage("build_embeddings", "running", progress=84, message="重建页面语义索引")
    chunks_indexed = EmbeddingIndexService(context.db).rebuild_page(page.id)
    context.stage(
        "build_embeddings",
        "success",
        progress=90,
        message="页面语义索引已更新",
        detail={"chunks_indexed": chunks_indexed},
    )

    context.stage("rebuild_graph", "running", progress=94, message="重建知识图谱")
    nodes_count, edges_count = GraphBuilder(context.db).rebuild_project(page.project_id)
    context.stage(
        "rebuild_graph",
        "success",
        progress=97,
        message="知识图谱已更新",
        detail={"nodes_count": nodes_count, "edges_count": edges_count},
    )
    return {
        "page_id": page.id,
        "path": page.path,
        "summary": summary,
        "version_number": version.version_number,
        "review_item_ids": [item.id for item in review_items],
        "chunks_indexed": chunks_indexed,
        "graph": {"nodes_count": nodes_count, "edges_count": edges_count},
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
registry.register(TASK_TYPE_INGEST_WIKI_PAGE, ingest_wiki_page_handler)
registry.register(TASK_TYPE_INGEST_SOURCE, ingest_source_handler)
registry.register(TASK_TYPE_EXTRACT_IMAGES, extract_images_handler)
registry.register(TASK_TYPE_BUILD_EMBEDDINGS, build_embeddings_handler)
registry.register(TASK_TYPE_REBUILD_PROJECT_EMBEDDINGS, rebuild_project_embeddings_handler)
registry.register(TASK_TYPE_DEEP_RESEARCH, deep_research_handler)
