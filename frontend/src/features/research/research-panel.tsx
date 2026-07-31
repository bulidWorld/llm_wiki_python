"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { FlaskConical, Play, Plus, RefreshCw } from "lucide-react";
import { FormEvent, useEffect, useMemo, useState } from "react";
import { listProjectTasks } from "@/features/tasks/api";
import { isActiveTask, Task } from "@/features/tasks/types";
import { TaskInlineStatus } from "@/features/tasks/task-status-badge";
import { createResearchTask, listResearchTasks, runResearchTask } from "./api";
import { ResearchTask, ResearchTaskInput } from "./types";

const emptyDraft: ResearchTaskInput = {
  title: "",
  query: "",
};

export function ResearchPanel({ projectId }: { projectId: string }) {
  const queryClient = useQueryClient();
  const [draft, setDraft] = useState<ResearchTaskInput>(emptyDraft);
  const [message, setMessage] = useState<string | null>(null);
  const [runningResearchId, setRunningResearchId] = useState<string | null>(null);

  const researchQuery = useQuery({
    queryKey: ["research-tasks", projectId],
    queryFn: () => listResearchTasks(projectId),
  });

  const tasksQuery = useQuery({
    queryKey: ["tasks", projectId, 50],
    queryFn: () => listProjectTasks(projectId, { limit: 50 }),
    refetchInterval: (query) => {
      const tasks = query.state.data ?? [];
      return tasks.some(isActiveTask) ? 2000 : false;
    },
  });

  const taskByResearchId = useMemo(() => {
    const map = new Map<string, Task>();
    for (const task of tasksQuery.data ?? []) {
      const researchTaskId = task.payload?.research_task_id;
      if (typeof researchTaskId === "string" && !map.has(researchTaskId)) {
        map.set(researchTaskId, task);
      }
    }
    return map;
  }, [tasksQuery.data]);

  useEffect(() => {
    setDraft(emptyDraft);
    setMessage(null);
    setRunningResearchId(null);
  }, [projectId]);

  useEffect(() => {
    const tasks = tasksQuery.data ?? [];
    if (tasks.some(isActiveTask)) {
      return;
    }
    if (tasks.some((task) => task.task_type === "deep_research")) {
      queryClient.invalidateQueries({ queryKey: ["research-tasks", projectId] });
      queryClient.invalidateQueries({ queryKey: ["sources", projectId] });
      queryClient.invalidateQueries({ queryKey: ["review-items", projectId] });
      queryClient.invalidateQueries({ queryKey: ["projects"] });
    }
  }, [projectId, queryClient, tasksQuery.data]);

  const createMutation = useMutation({
    mutationFn: (input: ResearchTaskInput) => createResearchTask(projectId, input),
    onSuccess: (task) => {
      queryClient.invalidateQueries({ queryKey: ["research-tasks", projectId] });
      setDraft(emptyDraft);
      setMessage(`研究任务已创建：${task.title}`);
    },
  });

  const runMutation = useMutation({
    mutationFn: runResearchTask,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["research-tasks", projectId] });
      queryClient.invalidateQueries({ queryKey: ["tasks", projectId] });
      queryClient.invalidateQueries({ queryKey: ["projects"] });
      setMessage("研究任务已提交");
    },
    onSettled: () => setRunningResearchId(null),
  });

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setMessage(null);
    createMutation.mutate({
      title: draft.title.trim(),
      query: draft.query.trim(),
    });
  }

  const tasks = researchQuery.data ?? [];
  const error = [
    researchQuery.error,
    tasksQuery.error,
    createMutation.error,
    runMutation.error,
  ].find((item): item is Error => item instanceof Error)?.message ?? null;

  return (
    <section className="min-h-full overflow-hidden bg-white">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#e1e7ee] px-5 py-4">
        <div>
          <h3 className="text-base font-semibold text-[#0d1720]">Deep Research</h3>
        </div>
        <button
          className="inline-flex h-8 w-8 items-center justify-center rounded border border-[#cfd8e3] text-[#0d1720] hover:bg-[#f3f6f8]"
          type="button"
          title="刷新"
          onClick={() => researchQuery.refetch()}
        >
          <RefreshCw className="h-4 w-4" aria-hidden="true" />
        </button>
      </div>

      <form className="grid gap-3 border-b border-[#e1e7ee] p-4 lg:grid-cols-[220px_minmax(0,1fr)_auto]" onSubmit={handleSubmit}>
        <label className="block">
          <span className="mb-1 block text-xs font-medium uppercase tracking-[0.08em] text-[#66768a]">主题</span>
          <input
            className="h-9 w-full rounded border border-[#cfd8e3] bg-white px-3 text-sm outline-none focus:border-[#0f766e]"
            maxLength={300}
            value={draft.title}
            onChange={(event) => setDraft({ ...draft, title: event.target.value })}
          />
        </label>
        <label className="block">
          <span className="mb-1 block text-xs font-medium uppercase tracking-[0.08em] text-[#66768a]">Query / URL</span>
          <input
            className="h-9 w-full rounded border border-[#cfd8e3] bg-white px-3 text-sm outline-none focus:border-[#0f766e]"
            value={draft.query}
            onChange={(event) => setDraft({ ...draft, query: event.target.value })}
          />
        </label>
        <button
          className="mt-5 inline-flex h-9 items-center justify-center gap-2 rounded bg-[#0f766e] px-3 text-sm font-medium text-white hover:bg-[#0d665f] disabled:cursor-not-allowed disabled:opacity-60 lg:mt-[22px]"
          type="submit"
          disabled={createMutation.isPending || draft.title.trim().length === 0 || draft.query.trim().length === 0}
        >
          <Plus className="h-4 w-4" aria-hidden="true" />
          {createMutation.isPending ? "创建中" : "创建"}
        </button>
      </form>

      {message ? <p className="border-b border-[#e1e7ee] bg-[#f0fdfa] px-4 py-2 text-sm text-[#0f766e]">{message}</p> : null}
      {error ? <p className="border-b border-[#e1e7ee] bg-[#fff1f2] px-4 py-2 text-sm text-red-700">{error}</p> : null}

      {researchQuery.isLoading ? (
        <p className="px-4 py-5 text-sm text-[#66768a]">正在加载研究任务</p>
      ) : tasks.length === 0 ? (
        <div className="flex min-h-28 flex-col items-center justify-center px-4 py-6 text-center text-sm text-[#66768a]">
          <FlaskConical className="mb-2 h-6 w-6 text-[#0f766e]" aria-hidden="true" />
          暂无研究任务。
        </div>
      ) : (
        <div className="divide-y divide-[#e1e7ee]">
          {tasks.map((task) => (
            <ResearchTaskRow
              key={task.id}
              task={task}
              workerTask={taskByResearchId.get(task.id) ?? null}
              running={runningResearchId === task.id && runMutation.isPending}
              onRun={() => {
                setMessage(null);
                setRunningResearchId(task.id);
                runMutation.mutate(task.id);
              }}
            />
          ))}
        </div>
      )}
    </section>
  );
}

function ResearchTaskRow({
  task,
  workerTask,
  running,
  onRun,
}: {
  task: ResearchTask;
  workerTask: Task | null;
  running: boolean;
  onRun: () => void;
}) {
  const fetched = Array.isArray(task.result?.fetched) ? task.result.fetched.length : 0;
  const failed = Array.isArray(task.result?.failed) ? task.result.failed.length : 0;
  const active = workerTask ? isActiveTask(workerTask) : false;

  return (
    <div className="grid gap-3 px-4 py-3 text-sm lg:grid-cols-[minmax(0,1fr)_180px_92px] lg:items-center">
      <div className="min-w-0">
        <div className="flex flex-wrap items-center gap-2">
          <span className="truncate font-medium text-[#0d1720]">{task.title}</span>
          <span className="rounded border border-[#d8e0e7] bg-[#f8fafb] px-2 py-1 text-xs text-[#0d1720]">
            {task.status}
          </span>
          {workerTask ? <TaskInlineStatus task={workerTask} /> : null}
        </div>
        <p className="mt-1 truncate text-xs text-[#66768a]" title={task.error_message || task.query}>
          {task.error_message || task.query}
        </p>
      </div>

      <div className="text-xs text-[#66768a]">
        <div>抓取成功 {fetched}</div>
        <div className="mt-1">失败 {failed}</div>
      </div>

      <button
        className="inline-flex h-8 items-center justify-center gap-2 rounded border border-[#cfd8e3] px-3 text-sm text-[#0d1720] hover:bg-[#f3f6f8] disabled:cursor-not-allowed disabled:opacity-60"
        type="button"
        disabled={running || active}
        onClick={onRun}
      >
        <Play className="h-4 w-4" aria-hidden="true" />
        {running || active ? "运行中" : "运行"}
      </button>
    </div>
  );
}
