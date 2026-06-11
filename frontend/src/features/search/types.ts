export type SearchMode = "keyword" | "vector" | "hybrid";

export type SearchResult = {
  type: "wiki_page";
  page_id: string;
  title: string;
  path: string;
  snippet: string;
  score: number;
  page_type: string;
  chunk_index: number | null;
};

export type SearchResponse = {
  results: SearchResult[];
};
