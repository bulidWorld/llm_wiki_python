"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { BookOpen, Plus, RotateCw, Save, Trash2 } from "lucide-react";
import { FormEvent, useEffect, useMemo, useState } from "react";
import {
  createExistingWikiPageIngestTask,
  createWikiPageIngestTask,
  deleteWikiPage,
  listWikiPages,
  updateWikiPageIngestTask,
} from "./api";
import { WikiPage, WikiPageInput } from "./types";

const emptyPage: WikiPageInput = {
  path: "wiki/notes/new-note.md",
  title: "",
  page_type: "note",
  content_md: "# New Note\n",
  frontmatter: { type: "note" },
  source_ids: [],
};

export function WikiPanel({
  projectId,
  focusedPageId,
}: {
  projectId: string;
  focusedPageId?: string | null;
}) {
  const queryClient = useQueryClient();
  const [selectedPageId, setSelectedPageId] = useState<string | null>(null);
  const [draft, setDraft] = useState<WikiPageInput>(emptyPage);
  const [isCreating, setIsCreating] = useState(false);

  const pagesQuery = useQuery({
    queryKey: ["wiki-pages", projectId],
    queryFn: () => listWikiPages(projectId),
  });

  const pages = pagesQuery.data ?? [];
  const selectedPage = useMemo(
    () => pages.find((page) => page.id === selectedPageId) ?? pages[0] ?? null,
    [pages, selectedPageId],
  );

  useEffect(() => {
    setSelectedPageId(null);
    setIsCreating(false);
    setDraft(emptyPage);
  }, [projectId]);

  useEffect(() => {
    if (focusedPageId) {
      saveMutation.reset();
      deleteMutation.reset();
      setSelectedPageId(focusedPageId);
      setIsCreating(false);
    }
  }, [focusedPageId]);

  useEffect(() => {
    if (isCreating) {
      setDraft(emptyPage);
      return;
    }
    if (selectedPage) {
      setDraft({
        path: selectedPage.path,
        title: selectedPage.title,
        page_type: selectedPage.page_type,
        content_md: selectedPage.content_md,
        frontmatter: selectedPage.frontmatter,
        source_ids: selectedPage.source_ids,
      });
    }
  }, [isCreating, selectedPage?.id]);

  const saveMutation = useMutation({
    mutationFn: (input: WikiPageInput) =>
      isCreating || !selectedPage
        ? createWikiPageIngestTask(projectId, input)
        : updateWikiPageIngestTask(selectedPage.id, input),
    onSuccess: ({ page }) => {
      queryClient.invalidateQueries({ queryKey: ["wiki-pages", projectId] });
      queryClient.invalidateQueries({ queryKey: ["projects"] });
      queryClient.invalidateQueries({ queryKey: ["tasks", projectId] });
      setSelectedPageId(page.id);
      setIsCreating(false);
    },
  });

  const ingestMutation = useMutation({
    mutationFn: createExistingWikiPageIngestTask,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["wiki-pages", projectId] });
      queryClient.invalidateQueries({ queryKey: ["tasks", projectId] });
      queryClient.invalidateQueries({ queryKey: ["projects"] });
    },
  });

  const deleteMutation = useMutation({
    mutationFn: deleteWikiPage,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["wiki-pages", projectId] });
      queryClient.invalidateQueries({ queryKey: ["projects"] });
      setSelectedPageId(null);
    },
  });

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!draft.title.trim() || !draft.path.trim()) {
      return;
    }
    saveMutation.mutate({
      ...draft,
      title: draft.title.trim(),
      path: draft.path.trim(),
      source_ids: draft.source_ids ?? [],
    });
  }

  const error =
    saveMutation.error instanceof Error
      ? saveMutation.error.message
      : ingestMutation.error instanceof Error
        ? ingestMutation.error.message
      : deleteMutation.error instanceof Error
        ? deleteMutation.error.message
        : null;

  return (
    <section id="wiki-panel" className="min-h-full overflow-hidden bg-white">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#e1e7ee] px-5 py-4">
        <div>
          <h3 className="text-base font-semibold text-[#0d1720]">Wiki 页面</h3>
        </div>
        <button
          className="inline-flex h-8 items-center gap-2 rounded border border-[#cfd8e3] px-3 text-sm text-[#0d1720] hover:bg-[#f3f6f8]"
          type="button"
          onClick={() => {
            saveMutation.reset();
            deleteMutation.reset();
            setIsCreating(true);
            setSelectedPageId(null);
          }}
        >
          <Plus className="h-4 w-4" aria-hidden="true" />
          新建
        </button>
      </div>

      <div className="grid min-h-[460px] grid-cols-1 lg:grid-cols-[280px_minmax(0,1fr)]">
        <div className="border-b border-[#e1e7ee] bg-[#fbfcfd] p-2 lg:border-b-0 lg:border-r">
          {pagesQuery.isLoading ? (
            <p className="p-3 text-sm text-[#66768a]">正在加载页面</p>
          ) : pages.length === 0 ? (
            <div className="flex min-h-36 flex-col items-center justify-center p-3 text-center text-sm text-[#66768a]">
              <BookOpen className="mb-2 h-6 w-6 text-[#2563eb]" aria-hidden="true" />
              还没有 Wiki 页面。
            </div>
          ) : (
            <div className="space-y-1">
              {pages.map((page) => (
                <button
                  className={`w-full rounded px-3 py-2 text-left text-sm ${
                    selectedPage?.id === page.id && !isCreating
                      ? "bg-[#e7f1ff] text-[#123b70]"
                      : "text-[#1b2733] hover:bg-white"
                  }`}
                  key={page.id}
                  type="button"
                  onClick={() => {
                    saveMutation.reset();
                    deleteMutation.reset();
                    setSelectedPageId(page.id);
                    setIsCreating(false);
                  }}
                >
                  <span className="block truncate font-medium">{page.title}</span>
                  <span className="mt-1 block truncate text-xs text-[#66768a]">{page.path}</span>
                </button>
              ))}
            </div>
          )}
        </div>

        <form className="min-w-0 p-4" onSubmit={handleSubmit}>
          {isCreating || selectedPage ? (
            <div className="space-y-3">
              <div className="grid grid-cols-1 gap-3 md:grid-cols-[minmax(0,1fr)_160px]">
                <label className="block">
                  <span className="mb-1 block text-xs font-medium uppercase tracking-[0.08em] text-[#66768a]">标题</span>
                  <input
                    className="h-9 w-full rounded border border-[#cfd8e3] px-3 text-sm outline-none focus:border-[#0f766e]"
                    required
                    value={draft.title}
                    onChange={(event) => setDraft({ ...draft, title: event.target.value })}
                  />
                </label>
                <label className="block">
                  <span className="mb-1 block text-xs font-medium uppercase tracking-[0.08em] text-[#66768a]">类型</span>
                  <input
                    className="h-9 w-full rounded border border-[#cfd8e3] px-3 text-sm outline-none focus:border-[#0f766e]"
                    value={draft.page_type}
                    onChange={(event) => setDraft({ ...draft, page_type: event.target.value })}
                  />
                </label>
              </div>

              <label className="block">
                <span className="mb-1 block text-xs font-medium uppercase tracking-[0.08em] text-[#66768a]">路径</span>
                <input
                  className="h-9 w-full rounded border border-[#cfd8e3] px-3 text-sm outline-none focus:border-[#0f766e]"
                  required
                  value={draft.path}
                  onChange={(event) => setDraft({ ...draft, path: event.target.value })}
                />
              </label>

              <label className="block">
                <span className="mb-1 block text-xs font-medium uppercase tracking-[0.08em] text-[#66768a]">Markdown</span>
                <textarea
                  className="min-h-72 w-full resize-y rounded border border-[#cfd8e3] bg-[#fbfcfd] px-3 py-2 font-mono text-sm leading-6 outline-none focus:border-[#0f766e]"
                  required
                  value={draft.content_md}
                  onChange={(event) => setDraft({ ...draft, content_md: event.target.value })}
                />
              </label>

              {error ? <p className="text-sm text-red-700">{error}</p> : null}

              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="text-xs text-[#66768a]">
                  {selectedPage && !isCreating
                    ? `hash ${selectedPage.content_hash?.slice(0, 12) ?? "none"}`
                    : "新页面"}
                </div>
                <div className="flex items-center gap-2">
                  {isCreating ? (
                    <button
                      className="inline-flex h-8 items-center gap-2 rounded border border-[#cfd8e3] px-3 text-sm text-[#0d1720] hover:bg-[#f3f6f8]"
                      type="button"
                      onClick={() => {
                        setIsCreating(false);
                        setDraft(emptyPage);
                      }}
                    >
                      取消
                    </button>
                  ) : null}
                  {selectedPage && !isCreating ? (
                    <button
                      className="inline-flex h-8 items-center gap-2 rounded border border-[#cfd8e3] px-3 text-sm text-[#0d1720] hover:bg-[#f3f6f8] disabled:opacity-50"
                      type="button"
                      disabled={ingestMutation.isPending}
                      onClick={() => ingestMutation.mutate(selectedPage.id)}
                    >
                      <RotateCw className="h-4 w-4" aria-hidden="true" />
                      {ingestMutation.isPending ? "摄入中" : "重新摄入"}
                    </button>
                  ) : null}
                  {selectedPage && !isCreating ? (
                    <button
                      className="inline-flex h-8 items-center gap-2 rounded border border-[#cfd8e3] px-3 text-sm text-[#0d1720] hover:bg-[#f3f6f8] disabled:opacity-50"
                      type="button"
                      disabled={deleteMutation.isPending}
                      onClick={() => {
                        if (window.confirm(`删除 Wiki 页面「${selectedPage.title}」？`)) {
                          deleteMutation.mutate(selectedPage.id);
                        }
                      }}
                    >
                      <Trash2 className="h-4 w-4" aria-hidden="true" />
                      删除
                    </button>
                  ) : null}
                  <button
                    className="inline-flex h-8 items-center gap-2 rounded bg-[#0f766e] px-4 text-sm font-medium text-white hover:bg-[#0d665f] disabled:opacity-60"
                    type="submit"
                    disabled={saveMutation.isPending || !draft.title.trim() || !draft.path.trim()}
                  >
                    <Save className="h-4 w-4" aria-hidden="true" />
                    {saveMutation.isPending ? "保存中" : "保存"}
                  </button>
                </div>
              </div>
            </div>
          ) : (
            <div className="flex h-full min-h-64 items-center justify-center text-sm text-[#66768a]">
              选择或创建一个 Wiki 页面。
            </div>
          )}
        </form>
      </div>
    </section>
  );
}
