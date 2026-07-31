from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.review_item import ReviewItem
from app.models.wiki_page import WikiPage
from app.schemas.review import ReviewItemCreate
from app.services.chunk_service import normalize_markdown
from app.services.review_service import ReviewService
from app.services.wikilink_parser import parse_wikilinks


MIN_USEFUL_CONTENT_CHARS = 80


@dataclass(frozen=True)
class QualityIssue:
    item_type: str
    title: str
    description: str
    severity: str
    check_key: str
    suggestion: dict


class WikiQualityService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.review = ReviewService(db)

    def inspect_page(self, page: WikiPage) -> list[ReviewItem]:
        issues = self.find_issues(page)
        created: list[ReviewItem] = []
        for issue in issues:
            existing = self._find_existing_open_item(page, issue)
            if existing is not None:
                created.append(existing)
                continue
            item = self.review.create_item(
                page.project_id,
                ReviewItemCreate(
                    page_id=page.id,
                    item_type=issue.item_type,  # type: ignore[arg-type]
                    title=issue.title,
                    description=issue.description,
                    severity=issue.severity,  # type: ignore[arg-type]
                    suggestion={
                        **issue.suggestion,
                        "origin": "wiki_ingest_quality",
                        "check_key": issue.check_key,
                    },
                ),
            )
            created.append(item)
        return created

    def find_issues(self, page: WikiPage) -> list[QualityIssue]:
        issues: list[QualityIssue] = []
        text = normalize_markdown(page.content_md)
        if len(text.strip()) < MIN_USEFUL_CONTENT_CHARS:
            issues.append(
                QualityIssue(
                    item_type="low_confidence",
                    title=f"页面内容过短：{page.title}",
                    description="页面正文较短，摘要、搜索和问答召回质量可能不足。",
                    severity="medium",
                    check_key="short_content",
                    suggestion={"content_length": len(text.strip())},
                )
            )

        if page.page_type != "source" and not page.source_ids:
            issues.append(
                QualityIssue(
                    item_type="missing_source",
                    title=f"页面缺少来源：{page.title}",
                    description="非 source 类型页面没有关联 source_ids，后续问答引用可能缺少依据。",
                    severity="medium",
                    check_key="missing_source_ids",
                    suggestion={"page_type": page.page_type},
                )
            )

        broken_links = self.find_broken_wikilinks(page)
        if broken_links:
            issues.append(
                QualityIssue(
                    item_type="weak_relation",
                    title=f"页面存在未解析 Wiki 链接：{page.title}",
                    description="部分 wikilink 没有匹配到同项目页面，知识图谱关系可能不完整。",
                    severity="low",
                    check_key="broken_wikilinks",
                    suggestion={"links": broken_links},
                )
            )
        return issues

    def find_broken_wikilinks(self, page: WikiPage) -> list[str]:
        links = parse_wikilinks(page.content_md)
        if not links:
            return []
        existing_pages = list(
            self.db.scalars(select(WikiPage).where(WikiPage.project_id == page.project_id)).all()
        )
        known_targets = {
            target
            for existing_page in existing_pages
            for target in {
                existing_page.title,
                existing_page.path,
                existing_page.path.removesuffix(".md"),
            }
        }
        broken: list[str] = []
        for link in links:
            target = link.target.strip()
            if target and target not in known_targets and target not in broken:
                broken.append(target)
        return broken

    def _find_existing_open_item(
        self,
        page: WikiPage,
        issue: QualityIssue,
    ) -> ReviewItem | None:
        stmt = select(ReviewItem).where(
            ReviewItem.project_id == page.project_id,
            ReviewItem.page_id == page.id,
            ReviewItem.item_type == issue.item_type,
            ReviewItem.status == "open",
        )
        for item in self.db.scalars(stmt).all():
            suggestion = item.suggestion or {}
            if suggestion.get("check_key") == issue.check_key:
                return item
        return None
