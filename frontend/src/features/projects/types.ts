export type ProjectStats = {
  sources_count: number;
  wiki_pages_count: number;
  running_tasks_count: number;
};

export type Project = {
  id: string;
  name: string;
  description: string | null;
  purpose: string | null;
  schema_text: string | null;
  root_path: string | null;
  created_at: string;
  updated_at: string;
  stats: ProjectStats;
};

export type ProjectInput = {
  name: string;
  description?: string | null;
  purpose?: string | null;
  schema_text?: string | null;
};

