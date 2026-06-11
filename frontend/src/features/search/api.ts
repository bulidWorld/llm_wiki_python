import { apiRequest } from "@/lib/api";
import { Task } from "@/features/tasks/types";
import { SearchMode, SearchResponse } from "./types";

export function searchProject(projectId: string, input: { query: string; mode: SearchMode; limit: number }) {
  return apiRequest<SearchResponse>(`/projects/${projectId}/search`, {
    method: "POST",
    body: JSON.stringify(input),
  });
}

export function rebuildProjectEmbeddings(projectId: string) {
  return apiRequest<{ project_id: string; page_id: string | null; chunks_indexed: number; pages_indexed: number }>(
    `/projects/${projectId}/embeddings/rebuild`,
    {
      method: "POST",
    },
  );
}

export function createRebuildProjectEmbeddingsTask(projectId: string) {
  return apiRequest<Task>(`/projects/${projectId}/embeddings/rebuild-task`, {
    method: "POST",
  });
}
