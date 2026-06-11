from itertools import combinations

from sqlalchemy import delete, or_, select
from sqlalchemy.orm import Session
from starlette import status

from app.core.errors import AppError
from app.models.graph_edge import GraphEdge
from app.models.graph_node import GraphNode
from app.models.source import Source
from app.models.wiki_page import WikiPage
from app.services.project_service import ProjectService
from app.services.wikilink_parser import parse_wikilinks


EDGE_DIRECT_LINK = "direct_link"
EDGE_SOURCE_OVERLAP = "source_overlap"
EDGE_SAME_TYPE = "same_type"


class GraphBuilder:
    def __init__(self, db: Session) -> None:
        self.db = db

    def rebuild_project(self, project_id: str, *, commit: bool = True) -> tuple[int, int]:
        ProjectService(self.db).get_project(project_id)
        self._delete_project_graph(project_id)
        pages = list(
            self.db.scalars(
                select(WikiPage).where(WikiPage.project_id == project_id).order_by(WikiPage.path)
            ).all()
        )
        sources = list(
            self.db.scalars(
                select(Source).where(Source.project_id == project_id, Source.status != "deleted")
            ).all()
        )

        page_nodes: dict[str, GraphNode] = {}
        source_nodes: dict[str, GraphNode] = {}

        for page in pages:
            node = GraphNode(
                project_id=project_id,
                node_type="wiki_page",
                ref_id=page.id,
                label=page.title,
                node_metadata={
                    "path": page.path,
                    "page_type": page.page_type,
                    "source_ids": page.source_ids or [],
                    "community_id": None,
                },
            )
            self.db.add(node)
            page_nodes[page.id] = node

        for source in sources:
            node = GraphNode(
                project_id=project_id,
                node_type="source",
                ref_id=source.id,
                label=source.original_filename,
                node_metadata={
                    "file_type": source.file_type,
                    "status": source.status,
                    "community_id": None,
                },
            )
            self.db.add(node)
            source_nodes[source.id] = node

        self.db.flush()
        edge_specs = self._build_edge_specs(pages, page_nodes, source_nodes)
        community_ids = assign_connected_components(
            [*page_nodes.values(), *source_nodes.values()],
            edge_specs,
        )
        for node in [*page_nodes.values(), *source_nodes.values()]:
            metadata = node.node_metadata or {}
            metadata["community_id"] = community_ids.get(node.id)
            node.node_metadata = metadata

        for (source_node_id, target_node_id), spec in edge_specs.items():
            self.db.add(
                GraphEdge(
                    project_id=project_id,
                    source_node_id=source_node_id,
                    target_node_id=target_node_id,
                    edge_type=spec["edge_type"],
                    weight=round(float(spec["weight"]), 6),
                    signals=spec["signals"],
                )
            )

        if commit:
            self.db.commit()
        return len(page_nodes) + len(source_nodes), len(edge_specs)

    def get_graph(self, project_id: str) -> tuple[list[GraphNode], list[GraphEdge]]:
        ProjectService(self.db).get_project(project_id)
        nodes = list(
            self.db.scalars(
                select(GraphNode).where(GraphNode.project_id == project_id).order_by(GraphNode.label)
            ).all()
        )
        edges = list(
            self.db.scalars(
                select(GraphEdge)
                .where(GraphEdge.project_id == project_id)
                .order_by(GraphEdge.weight.desc())
            ).all()
        )
        return nodes, edges

    def get_neighbors(self, node_id: str) -> tuple[GraphNode, list[tuple[GraphNode, GraphEdge]]]:
        node = self.db.get(GraphNode, node_id)
        if node is None:
            raise AppError(
                code="GRAPH_NODE_NOT_FOUND",
                message="图谱节点不存在",
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"node_id": node_id},
            )

        edges = list(
            self.db.scalars(
                select(GraphEdge)
                .where(
                    GraphEdge.project_id == node.project_id,
                    or_(GraphEdge.source_node_id == node_id, GraphEdge.target_node_id == node_id),
                )
                .order_by(GraphEdge.weight.desc())
            ).all()
        )
        neighbor_ids = {
            edge.target_node_id if edge.source_node_id == node_id else edge.source_node_id
            for edge in edges
        }
        if not neighbor_ids:
            return node, []
        neighbors = {
            item.id: item
            for item in self.db.scalars(select(GraphNode).where(GraphNode.id.in_(neighbor_ids))).all()
        }
        return node, [
            (neighbors[edge.target_node_id if edge.source_node_id == node_id else edge.source_node_id], edge)
            for edge in edges
            if (edge.target_node_id if edge.source_node_id == node_id else edge.source_node_id) in neighbors
        ]

    def _delete_project_graph(self, project_id: str) -> None:
        self.db.execute(delete(GraphEdge).where(GraphEdge.project_id == project_id))
        self.db.execute(delete(GraphNode).where(GraphNode.project_id == project_id))
        self.db.flush()

    def _build_edge_specs(
        self,
        pages: list[WikiPage],
        page_nodes: dict[str, GraphNode],
        source_nodes: dict[str, GraphNode],
    ) -> dict[tuple[str, str], dict]:
        edge_specs: dict[tuple[str, str], dict] = {}
        page_by_lookup = build_page_lookup(pages)

        for page in pages:
            source_node = page_nodes[page.id]
            for link in parse_wikilinks(page.content_md):
                target_page = page_by_lookup.get(normalize_lookup(link.target))
                if target_page is None or target_page.id == page.id:
                    continue
                target_node = page_nodes[target_page.id]
                add_signal(
                    edge_specs,
                    source_node.id,
                    target_node.id,
                    EDGE_DIRECT_LINK,
                    "direct_link",
                    1.0,
                    3.0,
                )

            for source_id in page.source_ids or []:
                source_node_target = source_nodes.get(source_id)
                if source_node_target is None:
                    continue
                add_signal(
                    edge_specs,
                    source_node.id,
                    source_node_target.id,
                    EDGE_DIRECT_LINK,
                    "direct_link",
                    1.0,
                    3.0,
                )

        for left, right in combinations(pages, 2):
            left_sources = set(left.source_ids or [])
            right_sources = set(right.source_ids or [])
            overlap = left_sources & right_sources
            if overlap:
                add_signal(
                    edge_specs,
                    page_nodes[left.id].id,
                    page_nodes[right.id].id,
                    EDGE_SOURCE_OVERLAP,
                    "source_overlap",
                    float(len(overlap)),
                    4.0 * len(overlap),
                )
            if left.page_type == right.page_type:
                add_signal(
                    edge_specs,
                    page_nodes[left.id].id,
                    page_nodes[right.id].id,
                    EDGE_SAME_TYPE,
                    "type_affinity",
                    1.0,
                    1.0,
                )

        return edge_specs


def build_page_lookup(pages: list[WikiPage]) -> dict[str, WikiPage]:
    lookup: dict[str, WikiPage] = {}
    for page in pages:
        lookup[normalize_lookup(page.title)] = page
        lookup[normalize_lookup(page.path)] = page
        lookup[normalize_lookup(page.path.removesuffix(".md"))] = page
    return lookup


def normalize_lookup(value: str) -> str:
    return value.strip().lower()


def canonical_pair(left_id: str, right_id: str) -> tuple[str, str]:
    return (left_id, right_id) if left_id < right_id else (right_id, left_id)


def add_signal(
    edge_specs: dict[tuple[str, str], dict],
    left_id: str,
    right_id: str,
    edge_type: str,
    signal_name: str,
    signal_value: float,
    weight_value: float,
) -> None:
    source_node_id, target_node_id = canonical_pair(left_id, right_id)
    key = (source_node_id, target_node_id)
    spec = edge_specs.setdefault(
        key,
        {"edge_type": edge_type, "weight": 0.0, "signals": {}},
    )
    spec["weight"] += weight_value
    spec["signals"][signal_name] = spec["signals"].get(signal_name, 0) + signal_value
    if edge_type == EDGE_DIRECT_LINK:
        spec["edge_type"] = EDGE_DIRECT_LINK
    elif spec["edge_type"] != EDGE_DIRECT_LINK and edge_type == EDGE_SOURCE_OVERLAP:
        spec["edge_type"] = EDGE_SOURCE_OVERLAP


def assign_connected_components(
    nodes: list[GraphNode],
    edge_specs: dict[tuple[str, str], dict],
) -> dict[str, int]:
    adjacency = {node.id: set() for node in nodes}
    for left_id, right_id in edge_specs:
        adjacency.setdefault(left_id, set()).add(right_id)
        adjacency.setdefault(right_id, set()).add(left_id)

    community_ids: dict[str, int] = {}
    community_id = 0
    for node in nodes:
        if node.id in community_ids:
            continue
        stack = [node.id]
        while stack:
            current = stack.pop()
            if current in community_ids:
                continue
            community_ids[current] = community_id
            stack.extend(adjacency.get(current, set()) - set(community_ids))
        community_id += 1
    return community_ids
