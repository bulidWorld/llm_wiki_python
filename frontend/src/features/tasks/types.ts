export type TaskStatus = "pending" | "running" | "success" | "failed" | "cancelled";

export type Task = {
  id: string;
  project_id: string;
  source_id: string | null;
  task_type: string;
  status: TaskStatus;
  progress: number;
  message: string | null;
  payload: Record<string, unknown> | null;
  result: Record<string, unknown> | null;
  error_message: string | null;
  created_at: string;
  updated_at: string;
};

export function isActiveTask(task: Task | null | undefined) {
  return task?.status === "pending" || task?.status === "running";
}
