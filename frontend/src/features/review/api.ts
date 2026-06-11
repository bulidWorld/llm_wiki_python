import { apiRequest } from "@/lib/api";
import { ReviewItem, ReviewItemInput } from "./types";

export function listReviewItems(
  projectId: string,
  filters: { item_type?: string; severity?: string; status?: string },
) {
  const params = new URLSearchParams();
  if (filters.item_type && filters.item_type !== "all") {
    params.set("item_type", filters.item_type);
  }
  if (filters.severity && filters.severity !== "all") {
    params.set("severity", filters.severity);
  }
  if (filters.status && filters.status !== "all") {
    params.set("status", filters.status);
  }
  const query = params.toString();
  return apiRequest<ReviewItem[]>(`/projects/${projectId}/review-items${query ? `?${query}` : ""}`);
}

export function createReviewItem(projectId: string, input: ReviewItemInput) {
  return apiRequest<ReviewItem>(`/projects/${projectId}/review-items`, {
    method: "POST",
    body: JSON.stringify(input),
  });
}

export function applyReviewAction(itemId: string, action: string, comment?: string) {
  return apiRequest<ReviewItem>(`/review-items/${itemId}/action`, {
    method: "POST",
    body: JSON.stringify({ action, comment }),
  });
}
