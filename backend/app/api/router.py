from fastapi import APIRouter

from app.api.routes import (
    chat,
    embeddings,
    graph,
    health,
    projects,
    research,
    review,
    search,
    sources,
    tasks,
    wiki,
)

api_router = APIRouter()
api_router.include_router(health.router, tags=["system"])
api_router.include_router(projects.router, prefix="/projects", tags=["projects"])
api_router.include_router(sources.router, tags=["sources"])
api_router.include_router(tasks.router, tags=["tasks"])
api_router.include_router(wiki.router, tags=["wiki"])
api_router.include_router(embeddings.router, tags=["embeddings"])
api_router.include_router(search.router, tags=["search"])
api_router.include_router(chat.router, tags=["chat"])
api_router.include_router(graph.router, tags=["graph"])
api_router.include_router(review.router, tags=["review"])
api_router.include_router(research.router, tags=["research"])
