export type WikiPage = {
  id: string;
  project_id: string;
  path: string;
  title: string;
  page_type: string;
  content_md: string;
  frontmatter: Record<string, unknown> | null;
  source_ids: string[];
  content_hash: string | null;
  created_by: string | null;
  created_at: string;
  updated_at: string;
};

export type WikiPageInput = {
  path: string;
  title: string;
  page_type: string;
  content_md: string;
  frontmatter?: Record<string, unknown> | null;
  source_ids?: string[];
};

