"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Eye, FileUp, Play, RefreshCw, Trash2, Upload } from "lucide-react";
import { ChangeEvent, useEffect, useMemo, useRef, useState } from "react";
import { listProjectTasks } from "@/features/tasks/api";
import { isActiveTask, Task } from "@/features/tasks/types";
import { TaskInlineStatus } from "@/features/tasks/task-status-badge";
import { createGenerateSourcePageTask } from "@/features/wiki/api";
import { createParseTask, deleteSource, getParsedDocument, listSources, uploadSource } from "./api";
import { Source } from "./types";

export function SourcePanel({ projectId }: { projectId: string }) {
  const queryClient = useQueryClient();
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [previewSourceId, setPreviewSourceId] = useState<string | null>(null);
  const [busySourceId, setBusySourceId] = useState<string | null>(null);

  const sourcesQuery = useQuery({
    queryKey: ["sources", projectId],
    queryFn: () => listSources(projectId),
  });

  const tasksQuery = useQuery({
    queryKey: ["tasks", projectId],
    queryFn: () => listProjectTasks(projectId, { limit: 50 }),
    refetchInterval: (query) => {
      const tasks = query.state.data ?? [];
      return tasks.some(isActiveTask) ? 2000 : false;
    },
  });

  const latestTaskBySourceId = useMemo(() => {
    const bySource = new Map<string, Task>();
    for (const task of tasksQuery.data ?? []) {
      if (task.source_id && !bySource.has(task.source_id)) {
        bySource.set(task.source_id, task);
      }
    }
    return bySource;
  }, [tasksQuery.data]);

  useEffect(() => {
    setMessage(null);
    setPreviewSourceId(null);
    setBusySourceId(null);
    if (inputRef.current) {
      inputRef.current.value = "";
    }
  }, [projectId]);

  const uploadMutation = useMutation({
    mutationFn: (file: File) => uploadSource(projectId, file),
    onSuccess: (source) => {
      queryClient.invalidateQueries({ queryKey: ["sources", projectId] });
      queryClient.invalidateQueries({ queryKey: ["projects"] });
      setMessage(
        source.duplicate_source_id
          ? `已上传，检测到与 ${source.duplicate_source_id.slice(0, 8)} 重复`
          : "已上传",
      );
      if (inputRef.current) {
        inputRef.current.value = "";
      }
    },
  });

  const deleteMutation = useMutation({
    mutationFn: deleteSource,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["sources", projectId] });
      queryClient.invalidateQueries({ queryKey: ["projects"] });
    },
    onSettled: () => setBusySourceId(null),
  });

  const parseMutation = useMutation({
    mutationFn: createParseTask,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["sources", projectId] });
      queryClient.invalidateQueries({ queryKey: ["tasks", projectId] });
      queryClient.invalidateQueries({ queryKey: ["projects"] });
      setMessage("解析任务已提交");
    },
    onSettled: () => setBusySourceId(null),
  });

  const generateMutation = useMutation({
    mutationFn: createGenerateSourcePageTask,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["sources", projectId] });
      queryClient.invalidateQueries({ queryKey: ["tasks", projectId] });
      queryClient.invalidateQueries({ queryKey: ["wiki-pages", projectId] });
      queryClient.invalidateQueries({ queryKey: ["projects"] });
      setMessage("Wiki 生成任务已提交");
    },
    onSettled: () => setBusySourceId(null),
  });

  useEffect(() => {
    const tasks = tasksQuery.data ?? [];
    if (tasks.some(isActiveTask)) {
      return;
    }
    if (tasks.some((task) => task.status === "success")) {
      queryClient.invalidateQueries({ queryKey: ["sources", projectId] });
      queryClient.invalidateQueries({ queryKey: ["wiki-pages", projectId] });
      queryClient.invalidateQueries({ queryKey: ["projects"] });
      for (const task of tasks) {
        if (task.status === "success" && task.source_id) {
          queryClient.invalidateQueries({ queryKey: ["parsed-document", task.source_id] });
        }
      }
    }
  }, [projectId, queryClient, tasksQuery.data]);

  function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    setMessage(null);
    setPreviewSourceId(null);
    if (file) {
      uploadMutation.mutate(file);
    }
  }

  const sources = sourcesQuery.data ?? [];
  const error = [
    uploadMutation.error,
    parseMutation.error,
    generateMutation.error,
    tasksQuery.error,
    sourcesQuery.error,
  ].find((item): item is Error => item instanceof Error)?.message ?? null;

  return (
    <section className="overflow-hidden rounded border border-[#d8e0e7] bg-white">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#e1e7ee] px-4 py-3">
        <div>
          <h3 className="text-sm font-semibold text-[#0d1720]">资料</h3>
          <p className="mt-0.5 text-xs text-[#66768a]">上传后可解析，并生成 source Wiki 页面。</p>
        </div>
        <div className="flex items-center gap-2">
          <button
            className="inline-flex h-8 w-8 items-center justify-center rounded border border-[#cfd8e3] text-[#0d1720] hover:bg-[#f3f6f8]"
            type="button"
            title="刷新"
            onClick={() => sourcesQuery.refetch()}
          >
            <RefreshCw className="h-4 w-4" aria-hidden="true" />
          </button>
          <button
            className="inline-flex h-8 items-center gap-2 rounded bg-[#0f766e] px-3 text-sm font-medium text-white hover:bg-[#0d665f] disabled:cursor-not-allowed disabled:opacity-60"
            type="button"
            disabled={uploadMutation.isPending}
            onClick={() => inputRef.current?.click()}
          >
            <Upload className="h-4 w-4" aria-hidden="true" />
            {uploadMutation.isPending ? "上传中" : "上传"}
          </button>
          <input ref={inputRef} className="hidden" type="file" onChange={handleFileChange} />
        </div>
      </div>

      {message ? <p className="border-b border-[#e1e7ee] bg-[#f0fdfa] px-4 py-2 text-sm text-[#0f766e]">{message}</p> : null}
      {error ? <p className="border-b border-[#e1e7ee] bg-[#fff1f2] px-4 py-2 text-sm text-red-700">{error}</p> : null}

      <div className="overflow-x-auto">
        {sourcesQuery.isLoading ? (
          <p className="px-4 py-5 text-sm text-[#66768a]">正在加载资料</p>
        ) : sources.length === 0 ? (
          <div className="flex min-h-28 flex-col items-center justify-center px-4 py-6 text-center text-sm text-[#66768a]">
            <FileUp className="mb-2 h-6 w-6 text-[#0f766e]" aria-hidden="true" />
            还没有上传资料。
          </div>
        ) : (
          <table className="w-full min-w-[760px] border-collapse text-sm">
            <thead className="bg-[#f8fafb] text-left text-xs uppercase text-[#66768a]">
              <tr>
                <th className="px-4 py-2 font-medium">文件</th>
                <th className="px-3 py-2 font-medium">类型</th>
                <th className="px-3 py-2 font-medium">大小</th>
                <th className="px-3 py-2 font-medium">状态</th>
                <th className="px-3 py-2 font-medium">任务</th>
                <th className="px-3 py-2 font-medium">上传时间</th>
                <th className="px-4 py-2 font-medium">操作</th>
              </tr>
            </thead>
            <tbody>
              {sources.map((source) => (
                <SourceRow
                  key={source.id}
                  source={source}
                  latestTask={latestTaskBySourceId.get(source.id) ?? null}
                  busy={busySourceId === source.id}
                  onDelete={() => {
                    if (window.confirm(`删除资料「${source.original_filename}」？`)) {
                      setBusySourceId(source.id);
                      deleteMutation.mutate(source.id);
                    }
                  }}
                  onParse={() => {
                    setMessage(null);
                    setBusySourceId(source.id);
                    parseMutation.mutate(source.id);
                  }}
                  onPreview={() => setPreviewSourceId(source.id)}
                  onGenerate={() => {
                    setMessage(null);
                    setBusySourceId(source.id);
                    generateMutation.mutate(source.id);
                  }}
                />
              ))}
            </tbody>
          </table>
        )}
      </div>

      {previewSourceId ? (
        <ParsedPreview sourceId={previewSourceId} onClose={() => setPreviewSourceId(null)} />
      ) : null}
    </section>
  );
}

function SourceRow({
  source,
  latestTask,
  busy,
  onDelete,
  onParse,
  onPreview,
  onGenerate,
}: {
  source: Source;
  latestTask: Task | null;
  busy: boolean;
  onDelete: () => void;
  onParse: () => void;
  onPreview: () => void;
  onGenerate: () => void;
}) {
  return (
    <tr className="border-t border-[#e1e7ee] hover:bg-[#fbfcfd]">
      <td className="max-w-[260px] px-4 py-3">
        <div className="truncate font-medium text-[#0d1720]" title={source.original_filename}>
          {source.original_filename}
        </div>
        <div className="mt-1 truncate text-xs text-[#66768a]" title={source.sha256}>
          sha256 {source.sha256.slice(0, 12)}
        </div>
      </td>
      <td className="px-3 py-3 text-[#66768a]">{source.file_type}</td>
      <td className="px-3 py-3 text-[#66768a]">{formatBytes(source.size_bytes)}</td>
      <td className="px-3 py-3">
        <span className="rounded border border-[#d8e0e7] bg-[#f8fafb] px-2 py-1 text-xs text-[#0d1720]">
          {source.status}
        </span>
        {source.error_message ? (
          <div className="mt-1 max-w-[160px] truncate text-xs text-red-700" title={source.error_message}>
            {source.error_message}
          </div>
        ) : null}
      </td>
      <td className="px-3 py-3">
        <TaskInlineStatus task={latestTask} />
      </td>
      <td className="px-3 py-3 text-[#66768a]">{formatDate(source.created_at)}</td>
      <td className="px-4 py-3">
        <div className="flex items-center gap-2">
          <button
            className="inline-flex h-8 w-8 items-center justify-center rounded border border-[#cfd8e3] text-[#0d1720] hover:bg-[#f3f6f8] disabled:cursor-not-allowed disabled:opacity-50"
            type="button"
            title="解析"
            disabled={busy || isActiveTask(latestTask) || source.status === "parsing"}
            onClick={onParse}
          >
            <Play className="h-4 w-4" aria-hidden="true" />
          </button>
          <button
            className="inline-flex h-8 w-8 items-center justify-center rounded border border-[#cfd8e3] text-[#0d1720] hover:bg-[#f3f6f8] disabled:cursor-not-allowed disabled:opacity-50"
            type="button"
            title="预览解析结果"
            disabled={source.status !== "parsed"}
            onClick={onPreview}
          >
            <Eye className="h-4 w-4" aria-hidden="true" />
          </button>
          <button
            className="inline-flex h-8 items-center justify-center rounded border border-[#cfd8e3] px-2 text-xs font-medium text-[#0d1720] hover:bg-[#f3f6f8] disabled:cursor-not-allowed disabled:opacity-50"
            type="button"
            title="生成 source Wiki 页面"
            disabled={busy || isActiveTask(latestTask) || source.status !== "parsed"}
            onClick={onGenerate}
          >
            Wiki
          </button>
          <button
            className="inline-flex h-8 w-8 items-center justify-center rounded border border-[#cfd8e3] text-[#0d1720] hover:bg-[#f3f6f8] disabled:cursor-not-allowed disabled:opacity-50"
            type="button"
            title="删除"
            disabled={busy}
            onClick={onDelete}
          >
            <Trash2 className="h-4 w-4" aria-hidden="true" />
          </button>
        </div>
      </td>
    </tr>
  );
}

function ParsedPreview({ sourceId, onClose }: { sourceId: string; onClose: () => void }) {
  const parsedQuery = useQuery({
    queryKey: ["parsed-document", sourceId],
    queryFn: () => getParsedDocument(sourceId),
  });

  return (
    <div className="border-t border-[#e1e7ee] p-4">
      <div className="mb-3 flex items-center justify-between gap-3">
        <h4 className="text-sm font-semibold text-[#0d1720]">解析结果</h4>
        <button
          className="h-8 rounded border border-[#cfd8e3] px-3 text-sm text-[#0d1720] hover:bg-[#f3f6f8]"
          type="button"
          onClick={onClose}
        >
          关闭
        </button>
      </div>
      {parsedQuery.isLoading ? (
        <p className="text-sm text-[#66768a]">正在读取解析结果</p>
      ) : parsedQuery.error instanceof Error ? (
        <p className="text-sm text-red-700">{parsedQuery.error.message}</p>
      ) : parsedQuery.data ? (
        <div className="rounded border border-[#d8e0e7] bg-[#f8fafb]">
          <div className="border-b border-[#e1e7ee] px-3 py-2 text-xs text-[#66768a]">
            {parsedQuery.data.parser || "parser"} · {parsedQuery.data.text_content.length} chars
          </div>
          <pre className="max-h-80 overflow-auto whitespace-pre-wrap p-3 text-sm leading-6 text-[#0d1720]">
            {parsedQuery.data.markdown_content}
          </pre>
        </div>
      ) : null}
    </div>
  );
}

function formatBytes(bytes: number) {
  if (bytes < 1024) {
    return `${bytes} B`;
  }
  if (bytes < 1024 * 1024) {
    return `${(bytes / 1024).toFixed(1)} KB`;
  }
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
}

function formatDate(value: string) {
  return new Intl.DateTimeFormat("zh-CN", {
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  }).format(new Date(value));
}
