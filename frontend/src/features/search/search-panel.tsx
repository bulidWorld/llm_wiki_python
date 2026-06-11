"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { DatabaseZap, ExternalLink, Search } from "lucide-react";
import { FormEvent, useEffect, useState } from "react";
import { createRebuildProjectEmbeddingsTask, searchProject } from "./api";
import { SearchMode, SearchResult } from "./types";

const modes: { label: string; value: SearchMode }[] = [
  { label: "混合", value: "hybrid" },
  { label: "关键词", value: "keyword" },
  { label: "向量", value: "vector" },
];

export function SearchPanel({
  projectId,
  onOpenPage,
}: {
  projectId: string;
  onOpenPage?: (pageId: string) => void;
}) {
  const queryClient = useQueryClient();
  const [query, setQuery] = useState("");
  const [mode, setMode] = useState<SearchMode>("hybrid");
  const [results, setResults] = useState<SearchResult[]>([]);
  const [message, setMessage] = useState<string | null>(null);

  useEffect(() => {
    setQuery("");
    setMode("hybrid");
    setResults([]);
    setMessage(null);
  }, [projectId]);

  const searchMutation = useMutation({
    mutationFn: () => searchProject(projectId, { query: query.trim(), mode, limit: 10 }),
    onSuccess: (data) => {
      setResults(data.results);
      setMessage(data.results.length === 0 ? "没有匹配结果" : null);
    },
  });

  const rebuildMutation = useMutation({
    mutationFn: () => createRebuildProjectEmbeddingsTask(projectId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["tasks", projectId] });
      setMessage("索引重建任务已提交");
    },
  });

  function handleSearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setMessage(null);
    if (!query.trim()) {
      setResults([]);
      setMessage("请输入搜索内容");
      return;
    }
    searchMutation.mutate();
  }

  const error =
    searchMutation.error instanceof Error
      ? searchMutation.error.message
      : rebuildMutation.error instanceof Error
        ? rebuildMutation.error.message
        : null;

  return (
    <section className="overflow-hidden rounded border border-[#d8e0e7] bg-white">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#e1e7ee] px-4 py-3">
        <div>
          <h3 className="text-sm font-semibold text-[#0d1720]">搜索</h3>
          <p className="mt-0.5 text-xs text-[#66768a]">检索 Wiki 页面，支持关键词、向量和混合排序。</p>
        </div>
        <button
          className="inline-flex h-8 items-center gap-2 rounded border border-[#cfd8e3] px-3 text-sm text-[#0d1720] hover:bg-[#f3f6f8] disabled:cursor-not-allowed disabled:opacity-60"
          type="button"
          disabled={rebuildMutation.isPending}
          onClick={() => {
            setMessage(null);
            rebuildMutation.mutate();
          }}
        >
          <DatabaseZap className="h-4 w-4" aria-hidden="true" />
          {rebuildMutation.isPending ? "提交中" : "重建索引"}
        </button>
      </div>

      <form className="grid gap-3 border-b border-[#e1e7ee] p-4 lg:grid-cols-[minmax(0,1fr)_auto_auto]" onSubmit={handleSearch}>
        <label className="relative block">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-[#66768a]" aria-hidden="true" />
          <input
            className="h-9 w-full rounded border border-[#cfd8e3] pl-9 pr-3 text-sm outline-none focus:border-[#0f766e]"
            placeholder="搜索 Wiki 内容"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
          />
        </label>

        <div className="inline-flex h-9 overflow-hidden rounded border border-[#cfd8e3] bg-[#f8fafb]">
          {modes.map((item) => (
            <button
              className={`px-3 text-sm ${
                mode === item.value ? "bg-[#0f766e] text-white" : "text-[#0d1720] hover:bg-white"
              }`}
              key={item.value}
              type="button"
              onClick={() => setMode(item.value)}
            >
              {item.label}
            </button>
          ))}
        </div>

        <button
          className="inline-flex h-9 items-center justify-center gap-2 rounded bg-[#0f766e] px-4 text-sm font-medium text-white hover:bg-[#0d665f] disabled:cursor-not-allowed disabled:opacity-60"
          type="submit"
          disabled={searchMutation.isPending}
        >
          <Search className="h-4 w-4" aria-hidden="true" />
          {searchMutation.isPending ? "搜索中" : "搜索"}
        </button>
      </form>

      {message ? <p className="border-b border-[#e1e7ee] bg-[#f0fdfa] px-4 py-2 text-sm text-[#0f766e]">{message}</p> : null}
      {error ? <p className="border-b border-[#e1e7ee] bg-[#fff1f2] px-4 py-2 text-sm text-red-700">{error}</p> : null}

      <div className="divide-y divide-[#e1e7ee]">
        {results.length === 0 ? (
          <div className="flex min-h-24 items-center px-4 text-sm text-[#66768a]">暂无搜索结果。</div>
        ) : (
          results.map((result) => (
            <article className="px-4 py-3 hover:bg-[#fbfcfd]" key={`${result.page_id}-${result.chunk_index ?? "page"}`}>
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="min-w-0">
                  <h4 className="truncate text-sm font-semibold text-[#0d1720]">{result.title}</h4>
                  <p className="mt-0.5 truncate text-xs text-[#66768a]">{result.path}</p>
                </div>
                <div className="flex items-center gap-2 text-xs text-[#66768a]">
                  <span className="rounded border border-[#d8e0e7] bg-[#f8fafb] px-2 py-1">{result.page_type}</span>
                  <span>{result.score.toFixed(3)}</span>
                  <button
                    className="inline-flex h-7 w-7 items-center justify-center rounded border border-[#cfd8e3] text-[#0d1720] hover:bg-white"
                    type="button"
                    title="打开页面"
                    onClick={() => onOpenPage?.(result.page_id)}
                  >
                    <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
                  </button>
                </div>
              </div>
              <p className="mt-2 line-clamp-2 text-sm leading-6 text-[#334155]">{result.snippet}</p>
            </article>
          ))
        )}
      </div>
    </section>
  );
}
