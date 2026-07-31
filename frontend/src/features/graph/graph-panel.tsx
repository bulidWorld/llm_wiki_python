"use client";

import * as d3 from "d3";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ExternalLink, GitFork, Network, RefreshCw, Search } from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";
import { getGraphNeighbors, getProjectGraph, rebuildProjectGraph } from "./api";
import { GraphEdge, GraphNode } from "./types";

export function GraphPanel({
  projectId,
  onOpenPage,
}: {
  projectId: string;
  onOpenPage?: (pageId: string) => void;
}) {
  const queryClient = useQueryClient();
  const [selectedNodeId, setSelectedNodeId] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [searchText, setSearchText] = useState("");
  const [nodeType, setNodeType] = useState("all");
  const [minWeight, setMinWeight] = useState(0);

  const graphQuery = useQuery({
    queryKey: ["graph", projectId],
    queryFn: () => getProjectGraph(projectId),
  });

  const graph = graphQuery.data ?? { nodes: [], edges: [] };
  const nodeTypes = useMemo(
    () => ["all", ...Array.from(new Set(graph.nodes.map((node) => node.node_type))).sort()],
    [graph.nodes],
  );
  const filteredGraph = useMemo(
    () => filterGraph(graph.nodes, graph.edges, searchText, nodeType, minWeight),
    [graph.nodes, graph.edges, searchText, nodeType, minWeight],
  );
  const selectedNode = useMemo(
    () =>
      filteredGraph.nodes.find((node) => node.id === selectedNodeId) ??
      filteredGraph.nodes[0] ??
      null,
    [filteredGraph.nodes, selectedNodeId],
  );

  const neighborsQuery = useQuery({
    queryKey: ["graph-neighbors", selectedNode?.id],
    queryFn: () => getGraphNeighbors(selectedNode!.id),
    enabled: Boolean(selectedNode?.id),
  });

  useEffect(() => {
    setSelectedNodeId(null);
    setMessage(null);
    setSearchText("");
    setNodeType("all");
    setMinWeight(0);
  }, [projectId]);

  const rebuildMutation = useMutation({
    mutationFn: () => rebuildProjectGraph(projectId),
    onSuccess: (result) => {
      queryClient.invalidateQueries({ queryKey: ["graph", projectId] });
      setMessage(`图谱已重建：${result.nodes_count} 个节点，${result.edges_count} 条边`);
    },
  });

  const error =
    graphQuery.error instanceof Error
      ? graphQuery.error.message
      : neighborsQuery.error instanceof Error
        ? neighborsQuery.error.message
        : rebuildMutation.error instanceof Error
          ? rebuildMutation.error.message
          : null;

  return (
    <section className="min-h-full overflow-hidden bg-white">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#e1e7ee] px-5 py-4">
        <div>
          <h3 className="text-base font-semibold text-[#0d1720]">知识图谱</h3>
        </div>
        <div className="flex items-center gap-2">
          <button
            className="inline-flex h-8 w-8 items-center justify-center rounded border border-[#cfd8e3] text-[#0d1720] hover:bg-[#f3f6f8]"
            type="button"
            title="刷新"
            onClick={() => graphQuery.refetch()}
          >
            <RefreshCw className="h-4 w-4" aria-hidden="true" />
          </button>
          <button
            className="inline-flex h-8 items-center gap-2 rounded border border-[#cfd8e3] px-3 text-sm text-[#0d1720] hover:bg-[#f3f6f8] disabled:cursor-not-allowed disabled:opacity-60"
            type="button"
            disabled={rebuildMutation.isPending}
            onClick={() => {
              setMessage(null);
              rebuildMutation.mutate();
            }}
          >
            <Network className="h-4 w-4" aria-hidden="true" />
            {rebuildMutation.isPending ? "重建中" : "重建图谱"}
          </button>
        </div>
      </div>

      {message ? <p className="border-b border-[#e1e7ee] bg-[#f0fdfa] px-4 py-2 text-sm text-[#0f766e]">{message}</p> : null}
      {error ? <p className="border-b border-[#e1e7ee] bg-[#fff1f2] px-4 py-2 text-sm text-red-700">{error}</p> : null}

      <div className="grid min-h-[360px] grid-cols-1 lg:grid-cols-[minmax(0,1fr)_320px]">
        <div className="min-w-0 border-b border-[#e1e7ee] lg:border-b-0 lg:border-r">
          <div className="grid grid-cols-3 divide-x divide-[#e1e7ee] border-b border-[#e1e7ee]">
            <Metric label="节点" value={filteredGraph.nodes.length} />
            <Metric label="边" value={filteredGraph.edges.length} />
            <Metric label="社区" value={countCommunities(filteredGraph.nodes)} />
          </div>

          {graphQuery.isLoading ? (
            <p className="p-4 text-sm text-[#66768a]">正在加载图谱</p>
          ) : graph.nodes.length === 0 ? (
            <div className="flex min-h-48 flex-col items-center justify-center p-4 text-center text-sm text-[#66768a]">
              <GitFork className="mb-2 h-6 w-6 text-[#2563eb]" aria-hidden="true" />
              暂无图谱节点。
            </div>
          ) : (
            <>
              <GraphFilters
                nodeTypes={nodeTypes}
                searchText={searchText}
                nodeType={nodeType}
                minWeight={minWeight}
                onSearchTextChange={setSearchText}
                onNodeTypeChange={setNodeType}
                onMinWeightChange={setMinWeight}
              />
              <GraphCanvas
                nodes={filteredGraph.nodes}
                edges={filteredGraph.edges}
                selectedNodeId={selectedNode?.id ?? null}
                onSelectNode={setSelectedNodeId}
              />
            </>
          )}
        </div>

        <aside className="bg-[#fbfcfd] p-4">
          <h4 className="text-xs font-semibold uppercase tracking-[0.08em] text-[#66768a]">邻居</h4>
          {selectedNode ? (
            <div className="mt-3">
              <div className="rounded border border-[#d8e0e7] bg-white p-3">
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <div className="truncate text-sm font-semibold text-[#0d1720]">{selectedNode.label}</div>
                    <div className="mt-1 text-xs text-[#66768a]">
                      community {String(selectedNode.node_metadata?.community_id ?? "-")}
                    </div>
                  </div>
                  {selectedNode.node_type === "wiki_page" ? (
                    <button
                      className="inline-flex h-7 w-7 items-center justify-center rounded border border-[#cfd8e3] bg-white text-[#0d1720] hover:bg-[#f3f6f8]"
                      type="button"
                      title="打开 Wiki 页面"
                      onClick={() => onOpenPage?.(selectedNode.ref_id)}
                    >
                      <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
                    </button>
                  ) : null}
                </div>
                <div className="mt-2 break-words text-xs text-[#66768a]">
                  {String(selectedNode.node_metadata?.path ?? selectedNode.node_metadata?.file_type ?? selectedNode.ref_id)}
                </div>
              </div>
              <div className="mt-3 space-y-2">
                {(neighborsQuery.data ?? []).map((neighbor) => (
                  <article className="rounded border border-[#d8e0e7] bg-white p-3" key={neighbor.edge.id}>
                    <div className="flex items-start justify-between gap-2">
                      <div className="min-w-0">
                        <div className="truncate text-sm font-medium text-[#0d1720]">{neighbor.node.label}</div>
                        <div className="mt-1 text-xs text-[#66768a]">{neighbor.edge.edge_type}</div>
                      </div>
                      <div className="text-xs font-medium text-[#0f766e]">{neighbor.edge.weight.toFixed(2)}</div>
                    </div>
                  </article>
                ))}
                {!neighborsQuery.isLoading && (neighborsQuery.data ?? []).length === 0 ? (
                  <p className="text-sm text-[#66768a]">暂无邻居。</p>
                ) : null}
              </div>
            </div>
          ) : (
            <p className="mt-3 text-sm text-[#66768a]">选择一个节点查看邻居。</p>
          )}
        </aside>
      </div>
    </section>
  );
}

function GraphFilters({
  nodeTypes,
  searchText,
  nodeType,
  minWeight,
  onSearchTextChange,
  onNodeTypeChange,
  onMinWeightChange,
}: {
  nodeTypes: string[];
  searchText: string;
  nodeType: string;
  minWeight: number;
  onSearchTextChange: (value: string) => void;
  onNodeTypeChange: (value: string) => void;
  onMinWeightChange: (value: number) => void;
}) {
  return (
    <div className="grid gap-3 border-b border-[#e1e7ee] p-4 md:grid-cols-[minmax(0,1fr)_160px_140px]">
      <label className="relative block">
        <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-[#66768a]" aria-hidden="true" />
        <input
          className="h-9 w-full rounded border border-[#cfd8e3] pl-9 pr-3 text-sm outline-none focus:border-[#0f766e]"
          placeholder="搜索节点"
          value={searchText}
          onChange={(event) => onSearchTextChange(event.target.value)}
        />
      </label>
      <select
        className="h-9 rounded border border-[#cfd8e3] bg-white px-3 text-sm outline-none focus:border-[#0f766e]"
        value={nodeType}
        onChange={(event) => onNodeTypeChange(event.target.value)}
      >
        {nodeTypes.map((type) => (
          <option key={type} value={type}>
            {type === "all" ? "全部类型" : type}
          </option>
        ))}
      </select>
      <label className="flex h-9 items-center gap-2 rounded border border-[#cfd8e3] bg-white px-3 text-sm">
        <span className="text-xs text-[#66768a]">权重</span>
        <input
          className="min-w-0 flex-1 outline-none"
          min={0}
          step={0.5}
          type="number"
          value={minWeight}
          onChange={(event) => onMinWeightChange(Number(event.target.value) || 0)}
        />
      </label>
    </div>
  );
}

function GraphCanvas({
  nodes,
  edges,
  selectedNodeId,
  onSelectNode,
}: {
  nodes: GraphNode[];
  edges: GraphEdge[];
  selectedNodeId: string | null;
  onSelectNode: (nodeId: string) => void;
}) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const svgRef = useRef<SVGSVGElement | null>(null);

  useEffect(() => {
    const svgElement = svgRef.current;
    const container = containerRef.current;
    if (!svgElement || !container || nodes.length === 0) {
      return;
    }

    const width = Math.max(container.clientWidth, 720);
    const height = 520;
    const nodeIds = new Set(nodes.map((node) => node.id));
    const graphLinks = edges
      .filter((edge) => nodeIds.has(edge.source_node_id) && nodeIds.has(edge.target_node_id))
      .map((edge) => ({
        ...edge,
        source: edge.source_node_id,
        target: edge.target_node_id,
      }));
    const graphNodes: ForceNode[] = nodes.map((node) => ({
      ...node,
      radius: nodeRadius(node),
    }));
    const selectedNeighborIds = new Set(
      graphLinks
        .filter((edge) => edge.source_node_id === selectedNodeId || edge.target_node_id === selectedNodeId)
        .flatMap((edge) => [edge.source_node_id, edge.target_node_id]),
    );

    const svg = d3.select(svgElement);
    svg.selectAll("*").remove();
    svg.attr("viewBox", `0 0 ${width} ${height}`).attr("preserveAspectRatio", "xMidYMid meet");

    const defs = svg.append("defs");
    defs
      .append("filter")
      .attr("id", "graph-node-shadow")
      .attr("x", "-40%")
      .attr("y", "-40%")
      .attr("width", "180%")
      .attr("height", "180%")
      .append("feDropShadow")
      .attr("dx", 0)
      .attr("dy", 4)
      .attr("stdDeviation", 4)
      .attr("flood-color", "#0f172a")
      .attr("flood-opacity", 0.16);

    const zoomLayer = svg.append("g");
    const linkLayer = zoomLayer.append("g").attr("stroke-linecap", "round");
    const nodeLayer = zoomLayer.append("g");
    const labelLayer = zoomLayer.append("g");

    svg
      .append("rect")
      .attr("width", width)
      .attr("height", height)
      .attr("fill", "transparent")
      .lower();

    const zoom = d3
      .zoom<SVGSVGElement, unknown>()
      .scaleExtent([0.35, 2.5])
      .on("zoom", (event) => {
        zoomLayer.attr("transform", event.transform.toString());
      });
    svg.call(zoom);

    const link = linkLayer
      .selectAll<SVGLineElement, ForceLink>("line")
      .data(graphLinks, (edge) => edge.id)
      .join("line")
      .attr("stroke", (edge) => linkColor(edge, selectedNodeId))
      .attr("stroke-opacity", (edge) => linkOpacity(edge, selectedNodeId))
      .attr("stroke-width", (edge) => Math.min(1.3 + edge.weight / 2.5, 4.5));

    const nodeGroup = nodeLayer
      .selectAll<SVGGElement, ForceNode>("g")
      .data(graphNodes, (node) => node.id)
      .join("g")
      .attr("class", "cursor-grab")
      .on("click", (_event, node) => onSelectNode(node.id));

    nodeGroup
      .append("circle")
      .attr("r", (node) => node.radius + 7)
      .attr("fill", (node) => nodeHaloColor(node, selectedNodeId, selectedNeighborIds))
      .attr("opacity", (node) => nodeHaloOpacity(node, selectedNodeId, selectedNeighborIds));

    nodeGroup
      .append("circle")
      .attr("r", (node) => node.radius)
      .attr("fill", (node) => nodeColor(node))
      .attr("stroke", (node) => (node.id === selectedNodeId ? "#0d1720" : "#ffffff"))
      .attr("stroke-width", (node) => (node.id === selectedNodeId ? 3 : 2))
      .attr("filter", "url(#graph-node-shadow)")
      .attr("opacity", (node) => nodeOpacity(node, selectedNodeId, selectedNeighborIds));

    nodeGroup
      .append("text")
      .attr("fill", "#ffffff")
      .attr("font-size", 10)
      .attr("font-weight", 700)
      .attr("text-anchor", "middle")
      .attr("dominant-baseline", "central")
      .attr("pointer-events", "none")
      .text((node) => nodeInitial(node));

    const labels = labelLayer
      .selectAll<SVGTextElement, ForceNode>("text")
      .data(graphNodes, (node) => node.id)
      .join("text")
      .attr("fill", (node) => (node.id === selectedNodeId ? "#0d1720" : "#334155"))
      .attr("font-size", 11)
      .attr("font-weight", (node) => (node.id === selectedNodeId ? 700 : 500))
      .attr("text-anchor", "middle")
      .attr("paint-order", "stroke")
      .attr("stroke", "#f8fafb")
      .attr("stroke-width", 4)
      .attr("stroke-linejoin", "round")
      .attr("pointer-events", "none")
      .attr("opacity", (node) => nodeOpacity(node, selectedNodeId, selectedNeighborIds))
      .text((node) => truncateLabel(node.label));

    const simulation = d3
      .forceSimulation<ForceNode>(graphNodes)
      .force(
        "link",
        d3
          .forceLink<ForceNode, ForceLink>(graphLinks)
          .id((node) => node.id)
          .distance((edge) => Math.max(82, 170 - edge.weight * 18))
          .strength((edge) => Math.min(0.22 + edge.weight / 10, 0.78)),
      )
      .force("charge", d3.forceManyBody<ForceNode>().strength(-360))
      .force("center", d3.forceCenter(width / 2, height / 2))
      .force("collision", d3.forceCollide<ForceNode>().radius((node) => node.radius + 34).strength(0.9))
      .force("x", d3.forceX<ForceNode>(width / 2).strength(0.04))
      .force("y", d3.forceY<ForceNode>(height / 2).strength(0.05));

    const drag = d3
      .drag<SVGGElement, ForceNode>()
      .on("start", (event, node) => {
        if (!event.active) {
          simulation.alphaTarget(0.3).restart();
        }
        node.fx = node.x;
        node.fy = node.y;
      })
      .on("drag", (event, node) => {
        node.fx = event.x;
        node.fy = event.y;
      })
      .on("end", (event, node) => {
        if (!event.active) {
          simulation.alphaTarget(0);
        }
        node.fx = null;
        node.fy = null;
      });
    nodeGroup.call(drag);

    simulation.on("tick", () => {
      link
        .attr("x1", (edge) => linkSource(edge).x ?? width / 2)
        .attr("y1", (edge) => linkSource(edge).y ?? height / 2)
        .attr("x2", (edge) => linkTarget(edge).x ?? width / 2)
        .attr("y2", (edge) => linkTarget(edge).y ?? height / 2);

      nodeGroup.attr("transform", (node) => `translate(${node.x ?? width / 2},${node.y ?? height / 2})`);
      labels
        .attr("x", (node) => node.x ?? width / 2)
        .attr("y", (node) => (node.y ?? height / 2) + node.radius + 18);
    });

    return () => {
      simulation.stop();
      svg.on(".zoom", null);
    };
  }, [edges, nodes, onSelectNode, selectedNodeId]);

  return (
    <div ref={containerRef} className="min-h-[520px] overflow-hidden bg-[#f8fafb]">
      {nodes.length === 0 ? (
        <div className="flex min-h-[520px] items-center justify-center text-sm text-[#66768a]">没有匹配节点。</div>
      ) : null}
      <svg
        ref={svgRef}
        className={`h-[520px] w-full touch-none ${nodes.length === 0 ? "hidden" : "block"}`}
        role="img"
        aria-label="知识图谱力导向图"
      >
        <title>知识图谱力导向图</title>
      </svg>
    </div>
  );
}

function Metric({ label, value }: { label: string; value: number }) {
  return (
    <div className="px-4 py-3">
      <div className="text-xs text-[#66768a]">{label}</div>
      <div className="mt-1 text-xl font-semibold text-[#0d1720]">{value}</div>
    </div>
  );
}

function countCommunities(nodes: GraphNode[]) {
  return new Set(nodes.map((node) => node.node_metadata?.community_id).filter((value) => value !== undefined)).size;
}

function filterGraph(
  nodes: GraphNode[],
  edges: GraphEdge[],
  searchText: string,
  nodeType: string,
  minWeight: number,
) {
  const query = searchText.trim().toLowerCase();
  const filteredNodes = nodes.filter((node) => {
    const matchesType = nodeType === "all" || node.node_type === nodeType;
    const haystack = `${node.label} ${node.node_metadata?.path ?? ""} ${node.node_metadata?.file_type ?? ""}`.toLowerCase();
    const matchesSearch = !query || haystack.includes(query);
    return matchesType && matchesSearch;
  });
  const nodeIds = new Set(filteredNodes.map((node) => node.id));
  const filteredEdges = edges.filter(
    (edge) =>
      edge.weight >= minWeight &&
      nodeIds.has(edge.source_node_id) &&
      nodeIds.has(edge.target_node_id),
  );
  return { nodes: filteredNodes, edges: filteredEdges };
}

type ForceNode = GraphNode &
  d3.SimulationNodeDatum & {
    radius: number;
  };

type ForceLink = GraphEdge &
  d3.SimulationLinkDatum<ForceNode> & {
    source: string | ForceNode;
    target: string | ForceNode;
  };

function nodeRadius(node: GraphNode) {
  if (node.node_type === "source") {
    return 14;
  }
  if (node.node_type === "wiki_page") {
    return 18;
  }
  return 16;
}

function nodeColor(node: GraphNode) {
  if (node.node_type === "source") {
    return "#0f766e";
  }
  if (node.node_type === "wiki_page") {
    return "#2563eb";
  }
  return communityColor(node.node_metadata?.community_id);
}

function nodeInitial(node: GraphNode) {
  if (node.node_type === "source") {
    return "S";
  }
  if (node.node_type === "wiki_page") {
    return "W";
  }
  return node.node_type.slice(0, 1).toUpperCase();
}

function nodeOpacity(node: GraphNode, selectedNodeId: string | null, selectedNeighborIds: Set<string>) {
  if (!selectedNodeId || node.id === selectedNodeId || selectedNeighborIds.has(node.id)) {
    return 1;
  }
  return 0.24;
}

function nodeHaloColor(node: GraphNode, selectedNodeId: string | null, selectedNeighborIds: Set<string>) {
  if (node.id === selectedNodeId) {
    return "#dbeafe";
  }
  if (selectedNeighborIds.has(node.id)) {
    return "#ccfbf1";
  }
  return "#e2e8f0";
}

function nodeHaloOpacity(node: GraphNode, selectedNodeId: string | null, selectedNeighborIds: Set<string>) {
  if (!selectedNodeId) {
    return 0.22;
  }
  if (node.id === selectedNodeId || selectedNeighborIds.has(node.id)) {
    return 0.82;
  }
  return 0.06;
}

function linkSource(edge: ForceLink) {
  return typeof edge.source === "string" ? ({ x: 0, y: 0 } as ForceNode) : edge.source;
}

function linkTarget(edge: ForceLink) {
  return typeof edge.target === "string" ? ({ x: 0, y: 0 } as ForceNode) : edge.target;
}

function linkColor(edge: ForceLink, selectedNodeId: string | null) {
  if (!selectedNodeId) {
    return edge.edge_type === "same_type" ? "#94a3b8" : "#0f766e";
  }
  return edge.source_node_id === selectedNodeId || edge.target_node_id === selectedNodeId ? "#0f766e" : "#cbd5e1";
}

function linkOpacity(edge: ForceLink, selectedNodeId: string | null) {
  if (!selectedNodeId) {
    return 0.48;
  }
  return edge.source_node_id === selectedNodeId || edge.target_node_id === selectedNodeId ? 0.9 : 0.12;
}

function communityColor(value: unknown) {
  const colors = ["#0f766e", "#2563eb", "#b45309", "#7c3aed", "#be123c", "#15803d", "#9333ea"];
  const index = typeof value === "number" ? value : Number(value ?? 0);
  return colors[Math.abs(index) % colors.length];
}

function truncateLabel(value: string) {
  return value.length > 16 ? `${value.slice(0, 15)}...` : value;
}
