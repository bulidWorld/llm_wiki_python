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

export function createWikiPageIngestTask(projectId: string, input: WikiPageInput) {
  return apiRequest<{ page: WikiPage; task: Task }>(`/projects/${projectId}/wiki/pages/ingest-task`, {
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

export function updateWikiPageIngestTask(pageId: string, input: Partial<WikiPageInput>) {
  return apiRequest<{ page: WikiPage; task: Task }>(`/wiki/pages/${pageId}/ingest-task`, {
    method: "PUT",
    body: JSON.stringify(input),
  });
}

export function createExistingWikiPageIngestTask(pageId: string) {
  return apiRequest<Task>(`/wiki/pages/${pageId}/ingest-task`, {
    method: "POST",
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
