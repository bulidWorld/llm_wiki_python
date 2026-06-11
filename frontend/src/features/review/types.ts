export type ReviewItem = {
  id: string;
  project_id: string;
  page_id: string | null;
  source_id: string | null;
  item_type: string;
  title: string;
  description: string | null;
  severity: "low" | "medium" | "high" | "critical" | string;
  status: "open" | "accepted" | "rejected" | "fixed" | "ignored" | "merged" | string;
  suggestion: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
};

export type ReviewItemInput = {
  page_id?: string | null;
  source_id?: string | null;
  item_type: string;
  title: string;
  description?: string | null;
  severity: string;
  suggestion?: Record<string, unknown> | null;
};
