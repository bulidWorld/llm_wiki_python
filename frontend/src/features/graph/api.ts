import { apiRequest } from "@/lib/api";
import { GraphNeighbor, GraphResponse } from "./types";

export function getProjectGraph(projectId: string) {
  return apiRequest<GraphResponse>(`/projects/${projectId}/graph`);
}

export function rebuildProjectGraph(projectId: string) {
  return apiRequest<{ project_id: string; nodes_count: number; edges_count: number }>(
    `/projects/${projectId}/graph/rebuild`,
    {
      method: "POST",
    },
  );
}

export function getGraphNeighbors(nodeId: string) {
  return apiRequest<GraphNeighbor[]>(`/graph/nodes/${nodeId}/neighbors`);
}
