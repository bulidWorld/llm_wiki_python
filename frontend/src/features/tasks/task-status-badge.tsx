import { Task, TaskStatus } from "./types";

const statusLabels: Record<TaskStatus, string> = {
  pending: "等待",
  running: "运行中",
  success: "成功",
  failed: "失败",
  cancelled: "已取消",
};

const statusClassNames: Record<TaskStatus, string> = {
  pending: "border-[#cfd8e3] bg-[#f8fafb] text-[#4b5c6f]",
  running: "border-[#bfdbfe] bg-[#eff6ff] text-[#1d4ed8]",
  success: "border-[#bbf7d0] bg-[#f0fdf4] text-[#15803d]",
  failed: "border-[#fecaca] bg-[#fff1f2] text-[#b91c1c]",
  cancelled: "border-[#e5e7eb] bg-[#f3f4f6] text-[#6b7280]",
};

export function TaskStatusBadge({ status }: { status: TaskStatus }) {
  return (
    <span className={`inline-flex h-6 items-center rounded border px-2 text-xs ${statusClassNames[status]}`}>
      {statusLabels[status]}
    </span>
  );
}

export function TaskInlineStatus({ task }: { task: Task | null }) {
  if (!task) {
    return <span className="text-xs text-[#94a3b8]">无任务</span>;
  }

  return (
    <div className="min-w-[150px]">
      <div className="flex items-center gap-2">
        <TaskStatusBadge status={task.status} />
        <span className="text-xs text-[#66768a]">{task.progress}%</span>
      </div>
      <div className="mt-1 h-1.5 overflow-hidden rounded bg-[#e5eaf0]">
        <div className="h-full bg-[#2563eb]" style={{ width: `${task.progress}%` }} />
      </div>
      {task.message || task.error_message ? (
        <div
          className="mt-1 max-w-[180px] truncate text-xs text-[#66768a]"
          title={task.error_message || task.message || undefined}
        >
          {task.error_message || task.message}
        </div>
      ) : null}
    </div>
  );
}
