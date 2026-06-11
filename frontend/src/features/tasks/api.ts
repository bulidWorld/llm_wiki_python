import { apiRequest } from "@/lib/api";
import { Task } from "./types";

export function listProjectTasks(projectId: string, options?: { sourceId?: string; limit?: number }) {
  const params = new URLSearchParams();
  if (options?.sourceId) {
    params.set("source_id", options.sourceId);
  }
  if (options?.limit) {
    params.set("limit", String(options.limit));
  }
  const query = params.toString();
  return apiRequest<Task[]>(`/projects/${projectId}/tasks${query ? `?${query}` : ""}`);
}

export function getTask(taskId: string) {
  return apiRequest<Task>(`/tasks/${taskId}`);
}

export function cancelTask(taskId: string) {
  return apiRequest<Task>(`/tasks/${taskId}/cancel`, {
    method: "POST",
  });
}
