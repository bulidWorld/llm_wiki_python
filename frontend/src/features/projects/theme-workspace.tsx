"use client";

import {
  BookOpen,
  DatabaseZap,
  FileText,
  FlaskConical,
  GitFork,
  LucideIcon,
  MessageSquare,
  ShieldAlert,
} from "lucide-react";
import { useEffect, useState } from "react";
import { ChatPanel } from "@/features/chat/chat-panel";
import { GraphPanel } from "@/features/graph/graph-panel";
import { ResearchPanel } from "@/features/research/research-panel";
import { ReviewPanel } from "@/features/review/review-panel";
import { SearchPanel } from "@/features/search/search-panel";
import { SourcePanel } from "@/features/sources/source-panel";
import { TaskList } from "@/features/tasks/task-list";
import { WikiPanel } from "@/features/wiki/wiki-panel";
import { Project } from "./types";

export type ThemeId = "research" | "search" | "chat" | "graph" | "review" | "sources" | "wiki";
export type WorkspaceViewId = "tasks" | ThemeId;
type WorkspaceModuleId = "use" | "input";

type ThemeDefinition = {
  id: ThemeId;
  label: string;
  module: WorkspaceModuleId;
  icon: LucideIcon;
  getCount?: (project: Project) => number;
};

const themes: ThemeDefinition[] = [
  {
    id: "chat",
    label: "问答",
    module: "use",
    icon: MessageSquare,
  },
  {
    id: "search",
    label: "搜索",
    module: "use",
    icon: DatabaseZap,
  },
  {
    id: "graph",
    label: "知识图谱",
    module: "use",
    icon: GitFork,
  },
  {
    id: "sources",
    label: "资料",
    module: "input",
    icon: FileText,
    getCount: (project) => project.stats.sources_count,
  },
  {
    id: "research",
    label: "Deep Research",
    module: "input",
    icon: FlaskConical,
  },
  {
    id: "wiki",
    label: "Wiki 页面",
    module: "input",
    icon: BookOpen,
    getCount: (project) => project.stats.wiki_pages_count,
  },
  {
    id: "review",
    label: "审核队列",
    module: "input",
    icon: ShieldAlert,
  },
];

const modules: { id: WorkspaceModuleId; label: string; icon: LucideIcon }[] = [
  { id: "use", label: "知识使用", icon: MessageSquare },
  { id: "input", label: "知识输入", icon: FileText },
];

export function ProjectWorkspace({
  project,
  activeViewId,
  onSelectView,
}: {
  project: Project;
  activeViewId: WorkspaceViewId;
  onSelectView: (viewId: WorkspaceViewId) => void;
}) {
  const [activeModuleId, setActiveModuleId] = useState<WorkspaceModuleId>("use");
  const [lastViewByModule, setLastViewByModule] = useState<Record<WorkspaceModuleId, ThemeId>>({
    use: "chat",
    input: "sources",
  });
  const [focusedWikiPageId, setFocusedWikiPageId] = useState<string | null>(null);

  useEffect(() => {
    setActiveModuleId("use");
    setLastViewByModule({ use: "chat", input: "sources" });
    setFocusedWikiPageId(null);
  }, [project.id]);

  function selectModule(moduleId: WorkspaceModuleId) {
    setActiveModuleId(moduleId);
    onSelectView(lastViewByModule[moduleId]);
  }

  function selectTheme(themeId: ThemeId) {
    const moduleId = themes.find((theme) => theme.id === themeId)?.module ?? "use";
    setActiveModuleId(moduleId);
    setLastViewByModule((current) => ({ ...current, [moduleId]: themeId }));
    onSelectView(themeId);
  }

  function openWikiPage(pageId: string) {
    setFocusedWikiPageId(pageId);
    selectTheme("wiki");
  }

  return (
    <ThemeLayout
      project={project}
      activeModuleId={activeModuleId}
      activeViewId={activeViewId}
      focusedWikiPageId={focusedWikiPageId}
      onOpenWikiPage={openWikiPage}
      onSelectModule={selectModule}
      onSelectTheme={selectTheme}
    />
  );
}

function ThemeLayout({
  project,
  activeModuleId,
  activeViewId,
  focusedWikiPageId,
  onOpenWikiPage,
  onSelectModule,
  onSelectTheme,
}: {
  project: Project;
  activeModuleId: WorkspaceModuleId;
  activeViewId: WorkspaceViewId;
  focusedWikiPageId: string | null;
  onOpenWikiPage: (pageId: string) => void;
  onSelectModule: (moduleId: WorkspaceModuleId) => void;
  onSelectTheme: (themeId: ThemeId) => void;
}) {
  return (
    <div className="grid h-full min-h-0 grid-cols-1 grid-rows-[auto_minmax(0,1fr)] bg-white lg:grid-cols-[224px_minmax(0,1fr)] lg:grid-rows-1">
      <ThemeSidebar
        activeModuleId={activeModuleId}
        activeThemeId={activeViewId === "tasks" ? null : activeViewId}
        project={project}
        onSelectModule={onSelectModule}
        onSelectTheme={onSelectTheme}
      />
      <ThemeDetail
        activeViewId={activeViewId}
        focusedWikiPageId={focusedWikiPageId}
        projectId={project.id}
        onOpenWikiPage={onOpenWikiPage}
      />
    </div>
  );
}

function ThemeSidebar({
  activeModuleId,
  activeThemeId,
  project,
  onSelectModule,
  onSelectTheme,
}: {
  activeModuleId: WorkspaceModuleId;
  activeThemeId: ThemeId | null;
  project: Project;
  onSelectModule: (moduleId: WorkspaceModuleId) => void;
  onSelectTheme: (themeId: ThemeId) => void;
}) {
  const visibleThemes = themes.filter((theme) => theme.module === activeModuleId);

  return (
    <aside className="min-h-0 border-b border-[#e3e8ee] bg-[#f7f8fa] lg:border-b-0 lg:border-r">
      <div className="border-b border-[#e3e8ee] p-3">
        <div className="grid grid-cols-2 gap-1 rounded-md bg-[#e9edf2] p-1" role="group" aria-label="知识模块">
          {modules.map((module) => {
            const active = activeModuleId === module.id;
            return (
              <button
                aria-pressed={active}
                className={`inline-flex h-9 min-w-0 items-center justify-center gap-1.5 rounded px-2 text-sm font-medium transition ${
                  active ? "bg-white text-[#17202a] shadow-sm" : "text-[#667085] hover:text-[#17202a]"
                }`}
                key={module.id}
                type="button"
                onClick={() => onSelectModule(module.id)}
              >
                <module.icon className={`h-4 w-4 shrink-0 ${active ? "text-[#0f766e]" : ""}`} aria-hidden="true" />
                <span className="truncate">{module.label}</span>
              </button>
            );
          })}
        </div>
      </div>
      <ThemeList
        activeThemeId={activeThemeId}
        project={project}
        themes={visibleThemes}
        onSelectTheme={onSelectTheme}
      />
    </aside>
  );
}

function ThemeList({
  activeThemeId,
  project,
  themes,
  onSelectTheme,
}: {
  activeThemeId: ThemeId | null;
  project: Project;
  themes: ThemeDefinition[];
  onSelectTheme: (themeId: ThemeId) => void;
}) {
  return (
    <nav
      aria-label={themes[0]?.module === "input" ? "知识输入" : "知识使用"}
      className="flex gap-1 overflow-x-auto p-2 lg:h-[calc(100vh-130px)] lg:flex-col lg:overflow-y-auto lg:overflow-x-hidden lg:p-3"
    >
      {themes.map((theme) => {
        const active = activeThemeId === theme.id;
        const count = theme.getCount?.(project);
        return (
          <button
            className={`relative flex h-10 min-w-[132px] items-center gap-3 rounded px-3 text-left text-sm transition lg:min-w-0 ${
              active ? "bg-white font-medium text-[#17202a] shadow-sm" : "text-[#5f6b7a] hover:bg-white/70 hover:text-[#17202a]"
            }`}
            key={theme.id}
            type="button"
            onClick={() => onSelectTheme(theme.id)}
          >
            {active ? <span className="absolute inset-y-2 left-0 w-0.5 rounded bg-[#0f766e]" /> : null}
            <theme.icon className={`h-[18px] w-[18px] shrink-0 ${active ? "text-[#0f766e]" : "text-[#7b8794]"}`} aria-hidden="true" />
            <span className="min-w-0 flex-1 truncate">{theme.label}</span>
            {typeof count === "number" ? (
              <span className="min-w-5 shrink-0 text-right text-xs tabular-nums text-[#8a96a3]">{count}</span>
            ) : null}
          </button>
        );
      })}
    </nav>
  );
}

function ThemeDetail({
  activeViewId,
  focusedWikiPageId,
  projectId,
  onOpenWikiPage,
}: {
  activeViewId: WorkspaceViewId;
  focusedWikiPageId: string | null;
  projectId: string;
  onOpenWikiPage: (pageId: string) => void;
}) {
  return (
    <main className="min-h-0 min-w-0 overflow-auto bg-white">
      <div className="h-full min-h-0 w-full">
        {activeViewId === "tasks" ? <TaskList projectId={projectId} /> : null}
        {activeViewId === "research" ? <ResearchPanel projectId={projectId} /> : null}
        {activeViewId === "search" ? <SearchPanel projectId={projectId} onOpenPage={onOpenWikiPage} /> : null}
        {activeViewId === "chat" ? <ChatPanel projectId={projectId} /> : null}
        {activeViewId === "graph" ? <GraphPanel projectId={projectId} onOpenPage={onOpenWikiPage} /> : null}
        {activeViewId === "review" ? <ReviewPanel projectId={projectId} /> : null}
        {activeViewId === "sources" ? <SourcePanel projectId={projectId} /> : null}
        {activeViewId === "wiki" ? <WikiPanel projectId={projectId} focusedPageId={focusedWikiPageId} /> : null}
      </div>
    </main>
  );
}
