from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.graph import GraphNeighborRead, GraphRead, GraphRebuildResult
from app.services.graph_builder import GraphBuilder

router = APIRouter()


@router.get("/projects/{project_id}/graph", response_model=GraphRead)
def get_project_graph(project_id: str, db: Session = Depends(get_db)) -> GraphRead:
    nodes, edges = GraphBuilder(db).get_graph(project_id)
    return GraphRead(nodes=nodes, edges=edges)


@router.post("/projects/{project_id}/graph/rebuild", response_model=GraphRebuildResult)
def rebuild_project_graph(
    project_id: str,
    db: Session = Depends(get_db),
) -> GraphRebuildResult:
    nodes_count, edges_count = GraphBuilder(db).rebuild_project(project_id)
    return GraphRebuildResult(
        project_id=project_id,
        nodes_count=nodes_count,
        edges_count=edges_count,
    )


@router.get("/graph/nodes/{node_id}/neighbors", response_model=list[GraphNeighborRead])
def get_node_neighbors(node_id: str, db: Session = Depends(get_db)) -> list[GraphNeighborRead]:
    _, neighbors = GraphBuilder(db).get_neighbors(node_id)
    return [GraphNeighborRead(node=node, edge=edge) for node, edge in neighbors]
