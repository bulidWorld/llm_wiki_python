"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ExternalLink, GitFork, Network, RefreshCw, Search } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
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
    <section className="overflow-hidden rounded border border-[#d8e0e7] bg-white">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#e1e7ee] px-4 py-3">
        <div>
          <h3 className="text-sm font-semibold text-[#0d1720]">知识图谱</h3>
          <p className="mt-0.5 text-xs text-[#66768a]">查看 Wiki、资料和链接关系的结构化图数据。</p>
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
  const layout = useMemo(() => layoutNodes(nodes), [nodes]);
  const visibleNodeIds = new Set(nodes.map((node) => node.id));
  const selectedNeighborIds = new Set(
    edges
      .filter((edge) => edge.source_node_id === selectedNodeId || edge.target_node_id === selectedNodeId)
      .flatMap((edge) => [edge.source_node_id, edge.target_node_id]),
  );

  if (nodes.length === 0) {
    return <div className="flex min-h-[360px] items-center justify-center text-sm text-[#66768a]">没有匹配节点。</div>;
  }

  return (
    <div className="min-h-[420px] overflow-hidden bg-[#f8fafb]">
      <svg className="h-[420px] w-full" role="img" viewBox="0 0 900 420">
        <rect fill="#f8fafb" height="420" width="900" />
        {edges
          .filter((edge) => visibleNodeIds.has(edge.source_node_id) && visibleNodeIds.has(edge.target_node_id))
          .map((edge) => {
            const source = layout.get(edge.source_node_id);
            const target = layout.get(edge.target_node_id);
            if (!source || !target) {
              return null;
            }
            const related = edge.source_node_id === selectedNodeId || edge.target_node_id === selectedNodeId;
            return (
              <line
                key={edge.id}
                stroke={related ? "#0f766e" : "#cbd5e1"}
                strokeOpacity={related ? 0.9 : 0.55}
                strokeWidth={Math.min(1.5 + edge.weight / 4, 5)}
                x1={source.x}
                x2={target.x}
                y1={source.y}
                y2={target.y}
              />
            );
          })}
        {nodes.map((node) => {
          const point = layout.get(node.id);
          if (!point) {
            return null;
          }
          const selected = node.id === selectedNodeId;
          const dim = selectedNodeId && !selected && !selectedNeighborIds.has(node.id);
          return (
            <g
              className="cursor-pointer"
              key={node.id}
              opacity={dim ? 0.28 : 1}
              onClick={() => onSelectNode(node.id)}
            >
              <circle
                cx={point.x}
                cy={point.y}
                fill={communityColor(node.node_metadata?.community_id)}
                r={selected ? 16 : node.node_type === "source" ? 11 : 13}
                stroke={selected ? "#0d1720" : "#ffffff"}
                strokeWidth={selected ? 3 : 2}
              />
              <text
                fill="#0d1720"
                fontSize="11"
                textAnchor="middle"
                x={point.x}
                y={point.y + 27}
              >
                {truncateLabel(node.label)}
              </text>
            </g>
          );
        })}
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

function layoutNodes(nodes: GraphNode[]) {
  const centerX = 450;
  const centerY = 205;
  const radius = Math.max(80, Math.min(165, 46 + nodes.length * 8));
  const byCommunity = new Map<string, GraphNode[]>();
  for (const node of nodes) {
    const key = String(node.node_metadata?.community_id ?? "none");
    byCommunity.set(key, [...(byCommunity.get(key) ?? []), node]);
  }

  const layout = new Map<string, { x: number; y: number }>();
  const communities = Array.from(byCommunity.entries());
  communities.forEach(([, communityNodes], communityIndex) => {
    const communityAngle = (Math.PI * 2 * communityIndex) / Math.max(communities.length, 1);
    const communityCenterX = centerX + Math.cos(communityAngle) * Math.min(radius * 0.5, 90);
    const communityCenterY = centerY + Math.sin(communityAngle) * Math.min(radius * 0.35, 65);
    const localRadius = Math.max(34, Math.min(86, 24 + communityNodes.length * 7));
    communityNodes.forEach((node, index) => {
      const angle = (Math.PI * 2 * index) / Math.max(communityNodes.length, 1) + communityAngle / 3;
      layout.set(node.id, {
        x: communityCenterX + Math.cos(angle) * localRadius,
        y: communityCenterY + Math.sin(angle) * localRadius,
      });
    });
  });
  return layout;
}

function communityColor(value: unknown) {
  const colors = ["#0f766e", "#2563eb", "#b45309", "#7c3aed", "#be123c", "#15803d", "#9333ea"];
  const index = typeof value === "number" ? value : Number(value ?? 0);
  return colors[Math.abs(index) % colors.length];
}

function truncateLabel(value: string) {
  return value.length > 16 ? `${value.slice(0, 15)}...` : value;
}
