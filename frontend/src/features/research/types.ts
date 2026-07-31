import { Task } from "@/features/tasks/types";

export type ResearchTask = {
  id: string;
  project_id: string;
  task_id: string | null;
  title: string;
  query: string;
  status: string;
  result: Record<string, unknown> | null;
  error_message: string | null;
  created_at: string;
  updated_at: string;
};

export type ResearchTaskInput = {
  title: string;
  query: string;
};

export type ResearchRunTask = Task;
