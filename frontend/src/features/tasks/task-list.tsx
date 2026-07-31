"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Ban, RefreshCw } from "lucide-react";
import { cancelTask, listProjectTasks } from "./api";
import { isActiveTask, Task, TaskTimelineStage } from "./types";
import { TaskStatusBadge } from "./task-status-badge";

export function TaskList({ projectId }: { projectId: string }) {
  const queryClient = useQueryClient();
  const tasksQuery = useQuery({
    queryKey: ["tasks", projectId],
    queryFn: () => listProjectTasks(projectId, { limit: 20 }),
    refetchInterval: (query) => {
      const tasks = query.state.data ?? [];
      return tasks.some(isActiveTask) ? 2000 : false;
    },
  });

  const cancelMutation = useMutation({
    mutationFn: cancelTask,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["tasks", projectId] });
      queryClient.invalidateQueries({ queryKey: ["projects"] });
    },
  });

  const tasks = tasksQuery.data ?? [];

  return (
    <section className="min-h-full overflow-hidden bg-white">
      <div className="flex items-center justify-between gap-3 border-b border-[#e1e7ee] px-5 py-4">
        <div>
          <h3 className="text-base font-semibold text-[#0d1720]">最近任务</h3>
        </div>
        <button
          className="inline-flex h-8 w-8 items-center justify-center rounded border border-[#cfd8e3] text-[#0d1720] hover:bg-[#f3f6f8]"
          type="button"
          title="刷新"
          onClick={() => tasksQuery.refetch()}
        >
          <RefreshCw className="h-4 w-4" aria-hidden="true" />
        </button>
      </div>

      {tasksQuery.isLoading ? (
        <p className="px-4 py-5 text-sm text-[#66768a]">正在加载任务</p>
      ) : tasks.length === 0 ? (
        <p className="px-4 py-5 text-sm text-[#66768a]">暂无任务</p>
      ) : (
        <div className="divide-y divide-[#e1e7ee]">
          {tasks.map((task) => (
            <TaskListItem
              key={task.id}
              task={task}
              cancelling={cancelMutation.isPending}
              onCancel={() => cancelMutation.mutate(task.id)}
            />
          ))}
        </div>
      )}
    </section>
  );
}

function TaskListItem({
  task,
  cancelling,
  onCancel,
}: {
  task: Task;
  cancelling: boolean;
  onCancel: () => void;
}) {
  const active = isActiveTask(task);

  return (
    <div className="grid gap-3 px-4 py-3 text-sm md:grid-cols-[minmax(0,1fr)_180px_36px] md:items-center">
      <div className="min-w-0">
        <div className="flex min-w-0 flex-wrap items-center gap-2">
          <span className="truncate font-medium text-[#0d1720]">{taskTypeLabel(task.task_type)}</span>
          <TaskStatusBadge status={task.status} />
          <span className="text-xs text-[#66768a]">{formatDate(task.created_at)}</span>
        </div>
        <div className="mt-1 truncate text-xs text-[#66768a]" title={task.error_message || task.message || undefined}>
          {task.error_message || task.message || task.id}
        </div>
        <TaskTimeline task={task} />
      </div>

      <div>
        <div className="mb-1 flex items-center justify-between text-xs text-[#66768a]">
          <span>进度</span>
          <span>{task.progress}%</span>
        </div>
        <div className="h-2 overflow-hidden rounded bg-[#e5eaf0]">
          <div className="h-full bg-[#2563eb]" style={{ width: `${task.progress}%` }} />
        </div>
      </div>

      <button
        className="inline-flex h-8 w-8 items-center justify-center rounded border border-[#cfd8e3] text-[#0d1720] hover:bg-[#f3f6f8] disabled:cursor-not-allowed disabled:opacity-50"
        type="button"
        title="取消任务"
        disabled={!active || cancelling}
        onClick={onCancel}
      >
        <Ban className="h-4 w-4" aria-hidden="true" />
      </button>
    </div>
  );
}

function TaskTimeline({ task }: { task: Task }) {
  const timeline = Array.isArray(task.payload?.timeline) ? task.payload.timeline : [];
  if (timeline.length === 0) {
    return null;
  }

  const currentStageId = typeof task.payload?.current_stage === "string" ? task.payload.current_stage : null;

  return (
    <div className="mt-3 space-y-2">
      <div className="flex flex-wrap gap-2">
        {timeline.map((stage, index) => (
          <TimelineStep
            current={stage.id === currentStageId && isActiveTask(task)}
            index={index + 1}
            key={stage.id}
            stage={stage}
          />
        ))}
      </div>
      <StageSummary timeline={timeline} />
    </div>
  );
}

function TimelineStep({
  current,
  index,
  stage,
}: {
  current: boolean;
  index: number;
  stage: TaskTimelineStage;
}) {
  const className = stageClassName(stage.status, current);
  return (
    <div
      className={`flex min-h-8 items-center gap-2 rounded border px-2 py-1 text-xs ${className}`}
      title={stage.message || stage.label}
    >
      <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full border bg-white text-[11px]">
        {index}
      </span>
      <span className="truncate">{stage.label}</span>
    </div>
  );
}

function StageSummary({ timeline }: { timeline: TaskTimelineStage[] }) {
  const activeStage = timeline.find((stage) => stage.status === "running");
  const failedStage = timeline.find((stage) => stage.status === "failed" || stage.status === "cancelled");
  const stage = activeStage ?? failedStage ?? [...timeline].reverse().find((item) => item.status === "success");
  if (!stage?.message) {
    return null;
  }
  return (
    <div className="truncate text-xs text-[#66768a]" title={stage.message}>
      当前阶段：{stage.label} · {stage.message}
    </div>
  );
}

function stageClassName(status: TaskTimelineStage["status"], current: boolean) {
  if (status === "success") {
    return "border-[#badbcc] bg-[#f0fdf4] text-[#166534]";
  }
  if (status === "failed") {
    return "border-[#f1b5b5] bg-[#fff1f2] text-[#991b1b]";
  }
  if (status === "cancelled") {
    return "border-[#d0d7de] bg-[#f3f4f6] text-[#4b5563]";
  }
  if (status === "running" || current) {
    return "border-[#bfdbfe] bg-[#eff6ff] text-[#1d4ed8]";
  }
  if (status === "skipped") {
    return "border-[#e5e7eb] bg-[#f9fafb] text-[#6b7280]";
  }
  return "border-[#e1e7ee] bg-white text-[#66768a]";
}

export function taskTypeLabel(taskType: string) {
  const labels: Record<string, string> = {
    parse_source: "解析资料",
    ingest_source: "摄入资料",
    generate_wiki: "生成 Wiki",
    extract_images: "提取图片",
    ingest_wiki_page: "摄入 Wiki 页面",
    deep_research: "Deep Research",
    build_embeddings: "重建页面索引",
    rebuild_project_embeddings: "重建项目索引",
  };
  return labels[taskType] ?? taskType;
}

function formatDate(value: string) {
  return new Intl.DateTimeFormat("zh-CN", {
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  }).format(new Date(value));
}
