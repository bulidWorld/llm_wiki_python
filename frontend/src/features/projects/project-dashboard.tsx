"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Activity,
  BookOpen,
  Database,
  FileText,
  LayoutDashboard,
  Pencil,
  Plus,
  Server,
  X,
} from "lucide-react";
import { FormEvent, useMemo, useState } from "react";
import { ChatPanel } from "@/features/chat/chat-panel";
import { GraphPanel } from "@/features/graph/graph-panel";
import { ReviewPanel } from "@/features/review/review-panel";
import { SourcePanel } from "@/features/sources/source-panel";
import { SearchPanel } from "@/features/search/search-panel";
import { TaskList } from "@/features/tasks/task-list";
import { WikiPanel } from "@/features/wiki/wiki-panel";
import { createProject, getHealth, listProjects, updateProject } from "./api";
import { Project, ProjectInput } from "./types";

const emptyInput: ProjectInput = {
  name: "",
  description: "",
  purpose: "",
  schema_text: "页面类型包括 source、concept、entity、synthesis",
};

export function ProjectDashboard() {
  const queryClient = useQueryClient();
  const [selectedProjectId, setSelectedProjectId] = useState<string | null>(null);
  const [editingProject, setEditingProject] = useState<Project | null>(null);
  const [createOpen, setCreateOpen] = useState(false);
  const [editOpen, setEditOpen] = useState(false);

  const projectsQuery = useQuery({
    queryKey: ["projects"],
    queryFn: listProjects,
  });

  const healthQuery = useQuery({
    queryKey: ["health"],
    queryFn: getHealth,
  });

  const projects = projectsQuery.data ?? [];
  const selectedProject = useMemo(
    () => projects.find((project) => project.id === selectedProjectId) ?? projects[0] ?? null,
    [projects, selectedProjectId],
  );

  const createMutation = useMutation({
    mutationFn: createProject,
    onSuccess: (project) => {
      queryClient.invalidateQueries({ queryKey: ["projects"] });
      setSelectedProjectId(project.id);
      setCreateOpen(false);
      setEditingProject(null);
    },
  });

  const updateMutation = useMutation({
    mutationFn: ({ projectId, input }: { projectId: string; input: ProjectInput }) =>
      updateProject(projectId, input),
    onSuccess: (project) => {
      queryClient.invalidateQueries({ queryKey: ["projects"] });
      setSelectedProjectId(project.id);
      setEditOpen(false);
      setEditingProject(null);
    },
  });

  function startCreate() {
    createMutation.reset();
    updateMutation.reset();
    setEditingProject(null);
    setEditOpen(false);
    setCreateOpen(true);
  }

  function startEdit(project: Project) {
    createMutation.reset();
    updateMutation.reset();
    setCreateOpen(false);
    setEditingProject(project);
    setEditOpen(true);
  }

  function selectProject(project: Project) {
    createMutation.reset();
    updateMutation.reset();
    setSelectedProjectId(project.id);
    setCreateOpen(false);
    setEditOpen(false);
    setEditingProject(null);
  }

  return (
    <main className="min-h-screen bg-[#f3f6f8] text-ink">
      <header className="sticky top-0 z-20 border-b border-[#d8e0e7] bg-white/95 backdrop-blur">
        <div className="flex h-14 items-center justify-between gap-4 px-5">
          <div className="flex min-w-0 items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded bg-[#0f766e] text-white">
              <Database className="h-5 w-5" aria-hidden="true" />
            </div>
            <div className="min-w-0">
              <h1 className="truncate text-base font-semibold text-[#0d1720]">LLM Wiki</h1>
              <p className="truncate text-xs text-[#66768a]">
                {selectedProject?.name ?? "Python + Web 知识库平台"}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2 rounded border border-[#d8e0e7] bg-[#f8fafb] px-3 py-1.5 text-sm">
            <Server className="h-4 w-4 text-[#0f766e]" aria-hidden="true" />
            <span className="font-medium text-[#0d1720]">API</span>
            <span className="text-[#66768a]">
              {healthQuery.isSuccess
                ? `${healthQuery.data.status} · ${healthQuery.data.version}`
                : healthQuery.isLoading
                  ? "连接中"
                  : "未连接"}
            </span>
          </div>
        </div>
      </header>

      <div className="grid min-h-[calc(100vh-56px)] grid-cols-1 lg:grid-cols-[280px_minmax(0,1fr)]">
        <ProjectSidebar
          loading={projectsQuery.isLoading}
          projects={projects}
          selectedProject={selectedProject}
          onCreate={startCreate}
          onSelect={selectProject}
        />

        <section className="min-w-0 border-l border-[#d8e0e7] bg-[#f8fafb]">
          {selectedProject ? (
            <ProjectWorkspace project={selectedProject} onEdit={() => startEdit(selectedProject)} />
          ) : (
            <EmptyWorkspace onCreate={startCreate} />
          )}
        </section>
      </div>

      {createOpen ? (
        <ProjectDialog
          key="create-project"
          title="新建项目"
          initialValue={emptyInput}
          submitLabel="创建项目"
          pendingLabel="创建中"
          isPending={createMutation.isPending}
          error={createMutation.error instanceof Error ? createMutation.error.message : null}
          onClose={() => {
            createMutation.reset();
            setCreateOpen(false);
            setEditingProject(null);
          }}
          onSubmit={(input) => createMutation.mutate(input)}
        />
      ) : null}

      {editOpen && editingProject ? (
        <ProjectDialog
          key={`edit-${editingProject.id}`}
          title="编辑项目"
          initialValue={{
            name: editingProject.name,
            description: editingProject.description ?? "",
            purpose: editingProject.purpose ?? "",
            schema_text: editingProject.schema_text ?? "",
          }}
          submitLabel="保存"
          pendingLabel="保存中"
          isPending={updateMutation.isPending}
          error={updateMutation.error instanceof Error ? updateMutation.error.message : null}
          onClose={() => {
            updateMutation.reset();
            setEditOpen(false);
            setEditingProject(null);
          }}
          onSubmit={(input) => updateMutation.mutate({ projectId: editingProject.id, input })}
        />
      ) : null}
    </main>
  );
}

function ProjectSidebar({
  loading,
  projects,
  selectedProject,
  onCreate,
  onSelect,
}: {
  loading: boolean;
  projects: Project[];
  selectedProject: Project | null;
  onCreate: () => void;
  onSelect: (project: Project) => void;
}) {
  return (
    <aside className="bg-white">
      <div className="flex h-12 items-center justify-between border-b border-[#d8e0e7] px-4">
        <div className="flex items-center gap-2 text-sm font-semibold text-[#0d1720]">
          <LayoutDashboard className="h-4 w-4 text-[#2563eb]" aria-hidden="true" />
          项目
        </div>
        <button
          className="inline-flex h-8 w-8 items-center justify-center rounded border border-[#cfd8e3] text-[#0d1720] hover:bg-[#f3f6f8]"
          type="button"
          title="新建项目"
          onClick={onCreate}
        >
          <Plus className="h-4 w-4" aria-hidden="true" />
        </button>
      </div>

      <div className="h-[calc(100vh-104px)] overflow-auto p-2">
        {loading ? (
          <p className="px-3 py-4 text-sm text-[#66768a]">正在加载项目</p>
        ) : projects.length === 0 ? (
          <p className="px-3 py-4 text-sm text-[#66768a]">暂无项目</p>
        ) : (
          <div className="space-y-1">
            {projects.map((project) => {
              const active = selectedProject?.id === project.id;
              return (
                <button
                  className={`w-full rounded px-3 py-2.5 text-left transition ${
                    active
                      ? "bg-[#e7f1ff] text-[#123b70]"
                      : "text-[#1b2733] hover:bg-[#f3f6f8]"
                  }`}
                  key={project.id}
                  type="button"
                  onClick={() => onSelect(project)}
                >
                  <span className="block truncate text-sm font-medium">{project.name}</span>
                  <span className="mt-1 block truncate text-xs text-[#66768a]">
                    {project.description || "暂无描述"}
                  </span>
                </button>
              );
            })}
          </div>
        )}
      </div>
    </aside>
  );
}

function ProjectWorkspace({ project, onEdit }: { project: Project; onEdit: () => void }) {
  const [focusedWikiPageId, setFocusedWikiPageId] = useState<string | null>(null);
  const stats = [
    { label: "资料", value: project.stats.sources_count, icon: FileText, tone: "text-[#0f766e]" },
    { label: "Wiki", value: project.stats.wiki_pages_count, icon: BookOpen, tone: "text-[#2563eb]" },
    { label: "任务", value: project.stats.running_tasks_count, icon: Activity, tone: "text-[#b45309]" },
  ];

  return (
    <div className="mx-auto flex w-full max-w-7xl flex-col gap-4 p-4 xl:p-6">
      <div className="rounded border border-[#d8e0e7] bg-white">
        <div className="flex flex-wrap items-start justify-between gap-4 border-b border-[#e1e7ee] px-5 py-4">
          <div className="min-w-0">
            <div className="mb-1 text-xs font-medium uppercase tracking-[0.12em] text-[#66768a]">
              Knowledge Base
            </div>
            <h2 className="truncate text-2xl font-semibold text-[#0d1720]">{project.name}</h2>
            <p className="mt-2 max-w-3xl text-sm leading-6 text-[#66768a]">
              {project.description || "暂无描述"}
            </p>
          </div>
          <button
            className="inline-flex h-9 items-center gap-2 rounded border border-[#cfd8e3] px-3 text-sm text-[#0d1720] hover:bg-[#f3f6f8]"
            type="button"
            onClick={onEdit}
          >
            <Pencil className="h-4 w-4" aria-hidden="true" />
            编辑
          </button>
        </div>

        <div className="grid grid-cols-3 divide-x divide-[#e1e7ee]">
          {stats.map((item) => (
            <div className="flex min-h-20 items-center justify-between px-5 py-4" key={item.label}>
              <div>
                <div className="text-xs text-[#66768a]">{item.label}</div>
                <div className="mt-1 text-2xl font-semibold text-[#0d1720]">{item.value}</div>
              </div>
              <item.icon className={`h-5 w-5 ${item.tone}`} aria-hidden="true" />
            </div>
          ))}
        </div>
      </div>

      <TaskList projectId={project.id} />
      <SearchPanel
        projectId={project.id}
        onOpenPage={(pageId) => {
          setFocusedWikiPageId(pageId);
          window.setTimeout(() => {
            document.getElementById("wiki-panel")?.scrollIntoView({ behavior: "smooth", block: "start" });
          }, 0);
        }}
      />
      <ChatPanel projectId={project.id} />
      <GraphPanel
        projectId={project.id}
        onOpenPage={(pageId) => {
          setFocusedWikiPageId(pageId);
          window.setTimeout(() => {
            document.getElementById("wiki-panel")?.scrollIntoView({ behavior: "smooth", block: "start" });
          }, 0);
        }}
      />
      <ReviewPanel projectId={project.id} />
      <SourcePanel projectId={project.id} />
      <WikiPanel projectId={project.id} focusedPageId={focusedWikiPageId} />
    </div>
  );
}

function EmptyWorkspace({ onCreate }: { onCreate: () => void }) {
  return (
    <div className="flex min-h-[calc(100vh-56px)] items-center justify-center p-6">
      <div className="max-w-sm text-center">
        <div className="mx-auto mb-3 flex h-10 w-10 items-center justify-center rounded bg-white text-[#0f766e]">
          <Database className="h-5 w-5" aria-hidden="true" />
        </div>
        <h2 className="text-base font-semibold text-[#0d1720]">暂无项目</h2>
        <button
          className="mt-4 inline-flex h-9 items-center gap-2 rounded bg-[#0f766e] px-4 text-sm font-medium text-white hover:bg-[#0d665f]"
          type="button"
          onClick={onCreate}
        >
          <Plus className="h-4 w-4" aria-hidden="true" />
          新建项目
        </button>
      </div>
    </div>
  );
}

function ProjectDialog({
  title,
  initialValue,
  submitLabel,
  pendingLabel,
  isPending,
  error,
  onClose,
  onSubmit,
}: {
  title: string;
  initialValue: ProjectInput;
  submitLabel: string;
  pendingLabel: string;
  isPending: boolean;
  error: string | null;
  onClose: () => void;
  onSubmit: (input: ProjectInput) => void;
}) {
  const [draft, setDraft] = useState<ProjectInput>(initialValue);

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    onSubmit({
      name: draft.name.trim(),
      description: draft.description?.trim() || null,
      purpose: draft.purpose?.trim() || null,
      schema_text: draft.schema_text?.trim() || null,
    });
  }

  return (
    <div className="fixed inset-0 z-50 flex items-start justify-center bg-[#0d1720]/35 px-4 py-16">
      <form
        className="w-full max-w-xl overflow-hidden rounded border border-[#d8e0e7] bg-white shadow-xl"
        onSubmit={handleSubmit}
      >
        <div className="flex h-12 items-center justify-between border-b border-[#d8e0e7] px-4">
          <div className="text-sm font-semibold text-[#0d1720]">{title}</div>
          <button
            className="inline-flex h-8 w-8 items-center justify-center rounded border border-[#cfd8e3] text-[#0d1720] hover:bg-[#f3f6f8]"
            type="button"
            title="关闭"
            onClick={onClose}
          >
            <X className="h-4 w-4" aria-hidden="true" />
          </button>
        </div>

        <div className="space-y-4 p-4">
          <Field label="名称">
            <input
              className="h-9 w-full rounded border border-[#cfd8e3] bg-white px-3 text-sm outline-none focus:border-[#0f766e]"
              required
              maxLength={200}
              value={draft.name}
              onChange={(event) => setDraft({ ...draft, name: event.target.value })}
              autoFocus
            />
          </Field>

          <Field label="描述">
            <textarea
              className="min-h-20 w-full resize-y rounded border border-[#cfd8e3] bg-white px-3 py-2 text-sm outline-none focus:border-[#0f766e]"
              value={draft.description ?? ""}
              onChange={(event) => setDraft({ ...draft, description: event.target.value })}
            />
          </Field>

          <Field label="用途">
            <textarea
              className="min-h-24 w-full resize-y rounded border border-[#cfd8e3] bg-white px-3 py-2 text-sm outline-none focus:border-[#0f766e]"
              value={draft.purpose ?? ""}
              onChange={(event) => setDraft({ ...draft, purpose: event.target.value })}
            />
          </Field>

          <Field label="页面 Schema">
            <textarea
              className="min-h-24 w-full resize-y rounded border border-[#cfd8e3] bg-white px-3 py-2 text-sm outline-none focus:border-[#0f766e]"
              value={draft.schema_text ?? ""}
              onChange={(event) => setDraft({ ...draft, schema_text: event.target.value })}
            />
          </Field>

          {error ? <p className="text-sm text-red-700">{error}</p> : null}
        </div>

        <div className="flex items-center justify-end gap-2 border-t border-[#d8e0e7] bg-[#f8fafb] px-4 py-3">
          <button
            className="h-9 rounded border border-[#cfd8e3] px-3 text-sm text-[#0d1720] hover:bg-white"
            type="button"
            onClick={onClose}
          >
            取消
          </button>
          <button
            className="h-9 rounded bg-[#0f766e] px-4 text-sm font-medium text-white hover:bg-[#0d665f] disabled:cursor-not-allowed disabled:opacity-60"
            type="submit"
            disabled={isPending || draft.name.trim().length === 0}
          >
            {isPending ? pendingLabel : submitLabel}
          </button>
        </div>
      </form>
    </div>
  );
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <label className="block">
      <span className="mb-1.5 block text-xs font-medium uppercase tracking-[0.08em] text-[#66768a]">
        {label}
      </span>
      {children}
    </label>
  );
}
