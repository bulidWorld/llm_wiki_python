from datetime import datetime

from pydantic import BaseModel, ConfigDict


class GraphNodeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    node_type: str
    ref_id: str
    label: str
    node_metadata: dict | None
    created_at: datetime
    updated_at: datetime


class GraphEdgeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    source_node_id: str
    target_node_id: str
    edge_type: str
    weight: float
    signals: dict | None
    created_at: datetime


class GraphRead(BaseModel):
    nodes: list[GraphNodeRead]
    edges: list[GraphEdgeRead]


class GraphRebuildResult(BaseModel):
    project_id: str
    nodes_count: int
    edges_count: int


class GraphNeighborRead(BaseModel):
    node: GraphNodeRead
    edge: GraphEdgeRead
