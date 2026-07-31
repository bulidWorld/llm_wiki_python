export type TaskStatus = "pending" | "running" | "success" | "failed" | "cancelled";
export type TaskStageStatus = "pending" | "running" | "success" | "failed" | "cancelled" | "skipped";

export type TaskTimelineStage = {
  id: string;
  label: string;
  status: TaskStageStatus;
  message?: string | null;
  detail?: Record<string, unknown> | null;
  started_at?: string | null;
  finished_at?: string | null;
};

export type TaskPayload = Record<string, unknown> & {
  current_stage?: string;
  timeline?: TaskTimelineStage[];
};

export type Task = {
  id: string;
  project_id: string;
  source_id: string | null;
  task_type: string;
  status: TaskStatus;
  progress: number;
  message: string | null;
  payload: TaskPayload | null;
  result: Record<string, unknown> | null;
  error_message: string | null;
  created_at: string;
  updated_at: string;
};

export function isActiveTask(task: Task | null | undefined) {
  return task?.status === "pending" || task?.status === "running";
}
