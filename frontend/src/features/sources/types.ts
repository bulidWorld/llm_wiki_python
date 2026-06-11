export type Source = {
  id: string;
  project_id: string;
  filename: string;
  original_filename: string;
  file_type: string;
  mime_type: string | null;
  storage_path: string;
  sha256: string;
  size_bytes: number;
  status: string;
  parser: string | null;
  error_message: string | null;
  created_at: string;
  updated_at: string;
};

export type SourceUploadResponse = Source & {
  duplicate_source_id: string | null;
};

export type ParsedDocument = {
  id: string;
  project_id: string;
  source_id: string;
  title: string | null;
  text_content: string;
  markdown_content: string;
  metadata: Record<string, unknown> | null;
  parser: string | null;
  created_at: string;
  updated_at: string;
};
