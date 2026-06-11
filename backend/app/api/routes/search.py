from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.search import SearchRequest, SearchResponse
from app.services.search_service import SearchService

router = APIRouter()


@router.post("/projects/{project_id}/search", response_model=SearchResponse)
def search_project(
    project_id: str,
    request: SearchRequest,
    db: Session = Depends(get_db),
) -> SearchResponse:
    results = SearchService(db).search(
        project_id,
        query=request.query,
        mode=request.mode,
        limit=request.limit,
    )
    return SearchResponse(results=results)
