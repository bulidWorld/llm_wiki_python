import { apiRequest } from "@/lib/api";
import { ResearchTask, ResearchTaskInput, ResearchRunTask } from "./types";

export function listResearchTasks(projectId: string) {
  return apiRequest<ResearchTask[]>(`/projects/${projectId}/research-tasks`);
}

export function createResearchTask(projectId: string, input: ResearchTaskInput) {
  return apiRequest<ResearchTask>(`/projects/${projectId}/research-tasks`, {
    method: "POST",
    body: JSON.stringify(input),
  });
}

export function runResearchTask(researchTaskId: string) {
  return apiRequest<ResearchRunTask>(`/research-tasks/${researchTaskId}/run`, {
    method: "POST",
  });
}
