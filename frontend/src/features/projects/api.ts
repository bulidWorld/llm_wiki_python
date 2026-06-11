import { apiRequest } from "@/lib/api";
import { Project, ProjectInput } from "./types";

export function listProjects() {
  return apiRequest<Project[]>("/projects");
}

export function createProject(input: ProjectInput) {
  return apiRequest<Project>("/projects", {
    method: "POST",
    body: JSON.stringify(input),
  });
}

export function updateProject(projectId: string, input: ProjectInput) {
  return apiRequest<Project>(`/projects/${projectId}`, {
    method: "PUT",
    body: JSON.stringify(input),
  });
}

export function getHealth() {
  return apiRequest<{ status: string; version: string }>("/health");
}

