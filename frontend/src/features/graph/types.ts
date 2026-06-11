export type GraphNode = {
  id: string;
  project_id: string;
  node_type: "wiki_page" | "source" | string;
  ref_id: string;
  label: string;
  node_metadata: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
};

export type GraphEdge = {
  id: string;
  project_id: string;
  source_node_id: string;
  target_node_id: string;
  edge_type: string;
  weight: number;
  signals: Record<string, number> | null;
  created_at: string;
};

export type GraphResponse = {
  nodes: GraphNode[];
  edges: GraphEdge[];
};

export type GraphNeighbor = {
  node: GraphNode;
  edge: GraphEdge;
};
