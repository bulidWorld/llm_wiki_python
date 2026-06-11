import { apiRequest, getApiBaseUrl } from "@/lib/api";
import { Task } from "@/features/tasks/types";
import { ParsedDocument, Source, SourceUploadResponse } from "./types";

export function listSources(projectId: string) {
  return apiRequest<Source[]>(`/projects/${projectId}/sources`);
}

export async function uploadSource(projectId: string, file: File): Promise<SourceUploadResponse> {
  const formData = new FormData();
  formData.append("file", file);

  const response = await fetch(`${getApiBaseUrl()}/projects/${projectId}/sources/upload`, {
    method: "POST",
    body: formData,
  });

  if (!response.ok) {
    const payload = await response.json().catch(() => ({}));
    const message =
      typeof payload === "object" && payload !== null && "message" in payload
        ? String(payload.message)
        : "上传失败";
    throw new Error(message);
  }

  return response.json() as Promise<SourceUploadResponse>;
}

export function deleteSource(sourceId: string) {
  return apiRequest<Source>(`/sources/${sourceId}`, {
    method: "DELETE",
  });
}

export function parseSource(sourceId: string) {
  return apiRequest<ParsedDocument>(`/sources/${sourceId}/parse`, {
    method: "POST",
  });
}

export function createParseTask(sourceId: string) {
  return apiRequest<Task>(`/sources/${sourceId}/parse-task`, {
    method: "POST",
  });
}

export function getParsedDocument(sourceId: string) {
  return apiRequest<ParsedDocument>(`/sources/${sourceId}/parsed-document`);
}
