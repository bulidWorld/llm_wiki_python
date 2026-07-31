"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Activity, Check, ChevronDown, Database, FolderOpen, Pencil, Plus, X } from "lucide-react";
import { FormEvent, useMemo, useState } from "react";
import { createProject, listProjects, updateProject } from "./api";
import { ProjectWorkspace, WorkspaceViewId } from "./theme-workspace";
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
  const [projectSelectOpen, setProjectSelectOpen] = useState(false);
  const [createOpen, setCreateOpen] = useState(false);
  const [editOpen, setEditOpen] = useState(false);
  const [activeWorkspaceView, setActiveWorkspaceView] = useState<WorkspaceViewId>("chat");

  const projectsQuery = useQuery({
    queryKey: ["projects"],
    queryFn: listProjects,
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
      setActiveWorkspaceView("chat");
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
    setProjectSelectOpen(false);
    setEditOpen(false);
    setCreateOpen(true);
  }

  function startEdit(project: Project) {
    createMutation.reset();
    updateMutation.reset();
    setCreateOpen(false);
    setProjectSelectOpen(false);
    setEditingProject(project);
    setEditOpen(true);
  }

  function selectProject(project: Project) {
    createMutation.reset();
    updateMutation.reset();
    setSelectedProjectId(project.id);
    setActiveWorkspaceView("chat");
    setProjectSelectOpen(false);
    setCreateOpen(false);
    setEditOpen(false);
    setEditingProject(null);
  }

  return (
    <main className="min-h-screen bg-[#f3f6f8] text-ink">
      <header className="sticky top-0 z-20 border-b border-[#dde3e9] bg-white/95 backdrop-blur">
        <div className="flex min-h-14 items-center justify-between gap-3 px-3 py-2 sm:px-5">
          <div className="flex min-w-0 items-center gap-2 sm:gap-3">
            <div className="hidden h-9 w-9 items-center justify-center rounded bg-[#0f766e] text-white sm:flex">
              <Database className="h-5 w-5" aria-hidden="true" />
            </div>
            <h1 className="hidden shrink-0 text-base font-semibold text-[#17202a] sm:block">LLM Wiki</h1>

            <span className="hidden h-5 w-px bg-[#dde3e9] sm:block" aria-hidden="true" />

            <button
              className="inline-flex h-9 min-w-0 items-center gap-2 rounded px-2 text-sm text-[#17202a] hover:bg-[#f2f4f7] sm:px-3"
              type="button"
              onClick={() => {
                createMutation.reset();
                updateMutation.reset();
                setCreateOpen(false);
                setEditOpen(false);
                setEditingProject(null);
                setProjectSelectOpen(true);
              }}
            >
              <FolderOpen className="h-4 w-4 shrink-0 text-[#667085]" aria-hidden="true" />
              <span className="max-w-20 truncate font-medium sm:max-w-56">
                {projectsQuery.isLoading ? "加载中" : selectedProject?.name ?? "选择项目"}
              </span>
              <ChevronDown className="h-4 w-4 shrink-0 text-[#98a2b3]" aria-hidden="true" />
            </button>
          </div>

          <div className="flex min-w-0 shrink-0 items-center justify-end gap-1 sm:gap-2">
            {selectedProject ? (
              <button
                aria-pressed={activeWorkspaceView === "tasks"}
                className={`inline-flex h-9 items-center gap-2 rounded px-2.5 text-sm transition sm:px-3 ${
                  activeWorkspaceView === "tasks"
                    ? "bg-[#fff4dc] text-[#8a4b08]"
                    : "text-[#475467] hover:bg-[#f2f4f7] hover:text-[#17202a]"
                }`}
                type="button"
                title="查看最近任务"
                onClick={() => setActiveWorkspaceView("tasks")}
              >
                <Activity className="h-4 w-4" aria-hidden="true" />
                <span className="hidden sm:inline">任务</span>
                <span className="min-w-5 rounded bg-white/80 px-1.5 py-0.5 text-center text-xs font-semibold tabular-nums">
                  {selectedProject.stats.running_tasks_count}
                </span>
              </button>
            ) : null}

            {selectedProject ? (
              <button
                className="inline-flex h-9 w-9 items-center justify-center rounded text-[#475467] hover:bg-[#f2f4f7] hover:text-[#17202a]"
                type="button"
                title="编辑项目"
                onClick={() => startEdit(selectedProject)}
              >
                <Pencil className="h-4 w-4" aria-hidden="true" />
              </button>
            ) : null}

            <button
              className="inline-flex h-9 items-center gap-2 rounded bg-[#0f766e] px-2.5 text-sm font-medium text-white hover:bg-[#0d665f] sm:px-3"
              type="button"
              onClick={startCreate}
            >
              <Plus className="h-4 w-4" aria-hidden="true" />
              <span className="hidden sm:inline">新建项目</span>
            </button>
          </div>
        </div>
      </header>

      <div className="h-[calc(100vh-56px)] overflow-hidden">
        <section className="h-full min-h-0 min-w-0 bg-[#f8fafb]">
          {selectedProject ? (
            <ProjectWorkspace
              key={selectedProject.id}
              activeViewId={activeWorkspaceView}
              project={selectedProject}
              onSelectView={setActiveWorkspaceView}
            />
          ) : (
            <EmptyWorkspace onCreate={startCreate} />
          )}
        </section>
      </div>

      {projectSelectOpen ? (
        <ProjectSelectDialog
          loading={projectsQuery.isLoading}
          projects={projects}
          selectedProject={selectedProject}
          onClose={() => setProjectSelectOpen(false)}
          onCreate={startCreate}
          onSelect={selectProject}
        />
      ) : null}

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

function ProjectSelectDialog({
  loading,
  projects,
  selectedProject,
  onClose,
  onCreate,
  onSelect,
}: {
  loading: boolean;
  projects: Project[];
  selectedProject: Project | null;
  onClose: () => void;
  onCreate: () => void;
  onSelect: (project: Project) => void;
}) {
  return (
    <div className="fixed inset-0 z-50 flex items-start justify-center bg-[#0d1720]/35 px-4 py-16">
      <div className="w-full max-w-2xl overflow-hidden rounded border border-[#d8e0e7] bg-white shadow-xl">
        <div className="flex h-12 items-center justify-between border-b border-[#d8e0e7] px-4">
          <div className="flex min-w-0 items-center gap-2 text-sm font-semibold text-[#0d1720]">
            <FolderOpen className="h-4 w-4 text-[#2563eb]" aria-hidden="true" />
            选择项目
          </div>
          <button
            className="inline-flex h-8 w-8 items-center justify-center rounded border border-[#cfd8e3] text-[#0d1720] hover:bg-[#f3f6f8]"
            type="button"
            title="关闭"
            onClick={onClose}
          >
            <X className="h-4 w-4" aria-hidden="true" />
          </button>
        </div>

        <div className="max-h-[60vh] overflow-auto p-3">
          {loading ? (
            <p className="px-3 py-6 text-sm text-[#66768a]">正在加载项目</p>
          ) : projects.length === 0 ? (
            <div className="flex min-h-40 flex-col items-center justify-center px-4 py-8 text-center">
              <FolderOpen className="mb-3 h-7 w-7 text-[#2563eb]" aria-hidden="true" />
              <h3 className="text-sm font-semibold text-[#0d1720]">暂无项目</h3>
              <p className="mt-1 text-sm text-[#66768a]">创建一个项目后即可开始管理知识库。</p>
            </div>
          ) : (
            <div className="grid gap-2">
              {projects.map((project) => {
                const active = selectedProject?.id === project.id;
                return (
                  <button
                    className={`grid w-full grid-cols-[minmax(0,1fr)_auto] items-center gap-3 rounded border px-3 py-3 text-left transition ${
                      active
                        ? "border-[#b7d4ff] bg-[#e7f1ff] text-[#123b70]"
                        : "border-[#e1e7ee] text-[#1b2733] hover:bg-[#f8fafb]"
                    }`}
                    key={project.id}
                    type="button"
                    onClick={() => onSelect(project)}
                  >
                    <span className="min-w-0">
                      <span className="block truncate text-sm font-medium">{project.name}</span>
                      <span className="mt-1 block truncate text-xs text-[#66768a]">
                        {project.description || "暂无描述"}
                      </span>
                      <span className="mt-2 flex flex-wrap gap-2 text-xs text-[#66768a]">
                        <span className="rounded border border-[#d8e0e7] bg-white/80 px-2 py-0.5">
                          资料 {project.stats.sources_count}
                        </span>
                        <span className="rounded border border-[#d8e0e7] bg-white/80 px-2 py-0.5">
                          Wiki {project.stats.wiki_pages_count}
                        </span>
                        <span className="rounded border border-[#d8e0e7] bg-white/80 px-2 py-0.5">
                          任务 {project.stats.running_tasks_count}
                        </span>
                      </span>
                    </span>
                    {active ? <Check className="h-5 w-5 text-[#2563eb]" aria-hidden="true" /> : null}
                  </button>
                );
              })}
            </div>
          )}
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
            className="inline-flex h-9 items-center gap-2 rounded bg-[#0f766e] px-4 text-sm font-medium text-white hover:bg-[#0d665f]"
            type="button"
            onClick={onCreate}
          >
            <Plus className="h-4 w-4" aria-hidden="true" />
            新建项目
          </button>
        </div>
      </div>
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
