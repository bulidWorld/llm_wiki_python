import { apiRequest } from "@/lib/api";
import { ChatResponse, Conversation } from "./types";

export function listConversations(projectId: string) {
  return apiRequest<Conversation[]>(`/projects/${projectId}/conversations`);
}

export function createConversation(projectId: string, title?: string) {
  return apiRequest<Conversation>(`/projects/${projectId}/conversations`, {
    method: "POST",
    body: JSON.stringify({ title }),
  });
}

export function getConversation(conversationId: string) {
  return apiRequest<Conversation>(`/conversations/${conversationId}`);
}

export function askConversation(conversationId: string, content: string) {
  return apiRequest<ChatResponse>(`/conversations/${conversationId}/messages`, {
    method: "POST",
    body: JSON.stringify({ content, limit: 5 }),
  });
}
