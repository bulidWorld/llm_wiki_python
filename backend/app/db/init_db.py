from app.db.session import Base, engine
from app.models import (  # noqa: F401
    embedding,
    conversation,
    message,
    message_citation,
    graph_edge,
    graph_node,
    operation_log,
    parsed_document,
    project,
    review_item,
    source,
    task,
    wiki_page,
)


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
