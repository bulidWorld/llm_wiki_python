import { apiRequest } from "@/lib/api";
import { Task } from "@/features/tasks/types";
import { WikiPage, WikiPageInput } from "./types";

export function listWikiPages(projectId: string) {
  return apiRequest<WikiPage[]>(`/projects/${projectId}/wiki/pages`);
}

export function createWikiPage(projectId: string, input: WikiPageInput) {
  return apiRequest<WikiPage>(`/projects/${projectId}/wiki/pages`, {
    method: "POST",
    body: JSON.stringify(input),
  });
}

export function updateWikiPage(pageId: string, input: Partial<WikiPageInput>) {
  return apiRequest<WikiPage>(`/wiki/pages/${pageId}`, {
    method: "PUT",
    body: JSON.stringify(input),
  });
}

export function deleteWikiPage(pageId: string) {
  return apiRequest<WikiPage>(`/wiki/pages/${pageId}`, {
    method: "DELETE",
  });
}

export function generateSourcePage(sourceId: string) {
  return apiRequest<WikiPage>(`/sources/${sourceId}/generate-source-page`, {
    method: "POST",
  });
}

export function createGenerateSourcePageTask(sourceId: string) {
  return apiRequest<Task>(`/sources/${sourceId}/generate-source-page-task`, {
    method: "POST",
  });
}
