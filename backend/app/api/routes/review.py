from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.review import ReviewItemAction, ReviewItemCreate, ReviewItemRead
from app.services.review_service import ReviewService

router = APIRouter()


@router.post("/projects/{project_id}/review-items", response_model=ReviewItemRead, status_code=201)
def create_review_item(
    project_id: str,
    data: ReviewItemCreate,
    db: Session = Depends(get_db),
) -> ReviewItemRead:
    return ReviewItemRead.model_validate(ReviewService(db).create_item(project_id, data))


@router.get("/projects/{project_id}/review-items", response_model=list[ReviewItemRead])
def list_review_items(
    project_id: str,
    item_type: str | None = None,
    severity: str | None = None,
    status_filter: str | None = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
) -> list[ReviewItemRead]:
    items = ReviewService(db).list_items(
        project_id,
        item_type=item_type,
        severity=severity,
        item_status=status_filter,
    )
    return [ReviewItemRead.model_validate(item) for item in items]


@router.get("/review-items/{item_id}", response_model=ReviewItemRead)
def get_review_item(item_id: str, db: Session = Depends(get_db)) -> ReviewItemRead:
    return ReviewItemRead.model_validate(ReviewService(db).get_item(item_id))


@router.post("/review-items/{item_id}/action", response_model=ReviewItemRead)
def apply_review_action(
    item_id: str,
    data: ReviewItemAction,
    db: Session = Depends(get_db),
) -> ReviewItemRead:
    return ReviewItemRead.model_validate(ReviewService(db).apply_action(item_id, data))
