from fastapi.testclient import TestClient

from tests.test_sources import create_project


def create_graph_page(
    client: TestClient,
    project_id: str,
    *,
    path: str,
    title: str,
    content: str,
    page_type: str = "note",
    source_ids: list[str] | None = None,
) -> dict:
    response = client.post(
        f"/api/projects/{project_id}/wiki/pages",
        json={
            "path": path,
            "title": title,
            "page_type": page_type,
            "content_md": content,
            "frontmatter": {"type": page_type},
            "source_ids": source_ids or [],
        },
    )
    assert response.status_code == 201
    return response.json()


def test_rebuild_graph_parses_wikilinks_and_neighbors(client: TestClient) -> None:
    project_id = create_project(client)
    alpha = create_graph_page(
        client,
        project_id,
        path="wiki/concepts/alpha.md",
        title="Alpha",
        content="# Alpha\n\nSee [[Beta]] and [[wiki/concepts/gamma|Gamma page]].",
        page_type="concept",
    )
    beta = create_graph_page(
        client,
        project_id,
        path="wiki/concepts/beta.md",
        title="Beta",
        content="# Beta",
        page_type="concept",
    )
    gamma = create_graph_page(
        client,
        project_id,
        path="wiki/concepts/gamma.md",
        title="Gamma",
        content="# Gamma",
        page_type="entity",
    )

    rebuilt = client.post(f"/api/projects/{project_id}/graph/rebuild")
    assert rebuilt.status_code == 200
    assert rebuilt.json()["nodes_count"] == 3

    graph = client.get(f"/api/projects/{project_id}/graph")
    assert graph.status_code == 200
    nodes = graph.json()["nodes"]
    edges = graph.json()["edges"]
    assert len(nodes) == 3

    node_by_ref = {node["ref_id"]: node for node in nodes}
    alpha_node = node_by_ref[alpha["id"]]
    beta_node = node_by_ref[beta["id"]]
    gamma_node = node_by_ref[gamma["id"]]

    direct_pairs = {
        tuple(sorted([edge["source_node_id"], edge["target_node_id"]]))
        for edge in edges
        if edge["signals"].get("direct_link")
    }
    assert tuple(sorted([alpha_node["id"], beta_node["id"]])) in direct_pairs
    assert tuple(sorted([alpha_node["id"], gamma_node["id"]])) in direct_pairs

    neighbors = client.get(f"/api/graph/nodes/{alpha_node['id']}/neighbors")
    assert neighbors.status_code == 200
    neighbor_ids = {item["node"]["id"] for item in neighbors.json()}
    assert {beta_node["id"], gamma_node["id"]}.issubset(neighbor_ids)


def test_graph_source_overlap_same_type_and_rebuild_cleanup(client: TestClient) -> None:
    project_id = create_project(client)
    uploaded = client.post(
        f"/api/projects/{project_id}/sources/upload",
        files={"file": ("shared.md", b"# Shared", "text/markdown")},
    )
    assert uploaded.status_code == 201
    source_id = uploaded.json()["id"]

    first = create_graph_page(
        client,
        project_id,
        path="wiki/notes/first.md",
        title="First",
        content="# First\n\n[[Second]]",
        page_type="note",
        source_ids=[source_id],
    )
    second = create_graph_page(
        client,
        project_id,
        path="wiki/notes/second.md",
        title="Second",
        content="# Second",
        page_type="note",
        source_ids=[source_id],
    )

    graph = client.get(f"/api/projects/{project_id}/graph")
    assert graph.status_code == 200
    nodes = graph.json()["nodes"]
    edges = graph.json()["edges"]
    assert len(nodes) == 3

    node_by_ref = {node["ref_id"]: node for node in nodes}
    first_node = node_by_ref[first["id"]]
    second_node = node_by_ref[second["id"]]
    edge = next(
        item
        for item in edges
        if set([item["source_node_id"], item["target_node_id"]])
        == {first_node["id"], second_node["id"]}
    )
    assert edge["signals"]["direct_link"] == 1
    assert edge["signals"]["source_overlap"] == 1
    assert edge["signals"]["type_affinity"] == 1
    assert edge["weight"] == 8

    deleted = client.delete(f"/api/wiki/pages/{second['id']}")
    assert deleted.status_code == 200

    rebuilt = client.post(f"/api/projects/{project_id}/graph/rebuild")
    assert rebuilt.status_code == 200
    assert rebuilt.json()["nodes_count"] == 2

    graph_after_delete = client.get(f"/api/projects/{project_id}/graph")
    assert graph_after_delete.status_code == 200
    node_ref_ids = {node["ref_id"] for node in graph_after_delete.json()["nodes"]}
    assert second["id"] not in node_ref_ids
    assert first["id"] in node_ref_ids
    assert source_id in node_ref_ids
