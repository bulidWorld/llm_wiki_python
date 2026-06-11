"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Check, Eye, Plus, ShieldAlert, X } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { applyReviewAction, createReviewItem, listReviewItems } from "./api";
import { ReviewItem } from "./types";

const itemTypes = [
  "all",
  "possible_hallucination",
  "missing_source",
  "source_conflict",
  "duplicate_page",
  "low_confidence",
  "schema_violation",
  "weak_relation",
  "knowledge_gap",
];
const severities = ["all", "low", "medium", "high", "critical"];
const statuses = ["all", "open", "accepted", "rejected", "fixed", "ignored", "merged"];

export function ReviewPanel({ projectId }: { projectId: string }) {
  const queryClient = useQueryClient();
  const [itemType, setItemType] = useState("all");
  const [severity, setSeverity] = useState("all");
  const [status, setStatus] = useState("open");
  const [selectedItemId, setSelectedItemId] = useState<string | null>(null);
  const [comment, setComment] = useState("");

  const reviewQuery = useQuery({
    queryKey: ["review-items", projectId, itemType, severity, status],
    queryFn: () => listReviewItems(projectId, { item_type: itemType, severity, status }),
  });

  const items = reviewQuery.data ?? [];
  const selectedItem = useMemo(
    () => items.find((item) => item.id === selectedItemId) ?? items[0] ?? null,
    [items, selectedItemId],
  );

  useEffect(() => {
    setItemType("all");
    setSeverity("all");
    setStatus("open");
    setSelectedItemId(null);
    setComment("");
  }, [projectId]);

  const createMutation = useMutation({
    mutationFn: () =>
      createReviewItem(projectId, {
        item_type: "knowledge_gap",
        title: "待补充知识空白",
        description: "手动创建的审核项，可用于标记需要补充的 Wiki 内容。",
        severity: "medium",
        suggestion: { origin: "manual" },
      }),
    onSuccess: (item) => {
      queryClient.invalidateQueries({ queryKey: ["review-items", projectId] });
      setStatus("all");
      setSelectedItemId(item.id);
    },
  });

  const actionMutation = useMutation({
    mutationFn: ({ itemId, action }: { itemId: string; action: string }) =>
      applyReviewAction(itemId, action, comment.trim() || undefined),
    onSuccess: (item) => {
      queryClient.invalidateQueries({ queryKey: ["review-items", projectId] });
      setSelectedItemId(item.id);
      setComment("");
    },
  });

  const error =
    reviewQuery.error instanceof Error
      ? reviewQuery.error.message
      : createMutation.error instanceof Error
        ? createMutation.error.message
        : actionMutation.error instanceof Error
          ? actionMutation.error.message
          : null;

  return (
    <section className="overflow-hidden rounded border border-[#d8e0e7] bg-white">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#e1e7ee] px-4 py-3">
        <div>
          <h3 className="text-sm font-semibold text-[#0d1720]">审核队列</h3>
          <p className="mt-0.5 text-xs text-[#66768a]">处理低置信度、缺引用和结构问题。</p>
        </div>
        <button
          className="inline-flex h-8 items-center gap-2 rounded border border-[#cfd8e3] px-3 text-sm text-[#0d1720] hover:bg-[#f3f6f8] disabled:cursor-not-allowed disabled:opacity-60"
          type="button"
          disabled={createMutation.isPending}
          onClick={() => createMutation.mutate()}
        >
          <Plus className="h-4 w-4" aria-hidden="true" />
          新建审核项
        </button>
      </div>

      <div className="grid gap-3 border-b border-[#e1e7ee] p-4 md:grid-cols-3">
        <FilterSelect label="类型" value={itemType} options={itemTypes} onChange={setItemType} />
        <FilterSelect label="严重度" value={severity} options={severities} onChange={setSeverity} />
        <FilterSelect label="状态" value={status} options={statuses} onChange={setStatus} />
      </div>

      {error ? <p className="border-b border-[#e1e7ee] bg-[#fff1f2] px-4 py-2 text-sm text-red-700">{error}</p> : null}

      <div className="grid min-h-[360px] grid-cols-1 lg:grid-cols-[minmax(0,1fr)_340px]">
        <div className="min-w-0 border-b border-[#e1e7ee] lg:border-b-0 lg:border-r">
          {reviewQuery.isLoading ? (
            <p className="p-4 text-sm text-[#66768a]">正在加载审核项</p>
          ) : items.length === 0 ? (
            <div className="flex min-h-48 flex-col items-center justify-center p-4 text-center text-sm text-[#66768a]">
              <ShieldAlert className="mb-2 h-6 w-6 text-[#b45309]" aria-hidden="true" />
              当前筛选下没有审核项。
            </div>
          ) : (
            <div className="max-h-[360px] overflow-auto">
              {items.map((item) => (
                <button
                  className={`grid w-full grid-cols-[minmax(0,1fr)_auto] gap-3 border-b border-[#e1e7ee] px-4 py-3 text-left text-sm ${
                    selectedItem?.id === item.id ? "bg-[#fff7ed]" : "hover:bg-[#fbfcfd]"
                  }`}
                  key={item.id}
                  type="button"
                  onClick={() => setSelectedItemId(item.id)}
                >
                  <span className="min-w-0">
                    <span className="block truncate font-medium text-[#0d1720]">{item.title}</span>
                    <span className="mt-1 block truncate text-xs text-[#66768a]">{item.item_type}</span>
                  </span>
                  <span className="flex flex-col items-end gap-1">
                    <SeverityBadge severity={item.severity} />
                    <span className="text-xs text-[#66768a]">{item.status}</span>
                  </span>
                </button>
              ))}
            </div>
          )}
        </div>

        <ReviewDetail
          item={selectedItem}
          comment={comment}
          pending={actionMutation.isPending}
          onCommentChange={setComment}
          onAction={(action) => {
            if (selectedItem) {
              actionMutation.mutate({ itemId: selectedItem.id, action });
            }
          }}
        />
      </div>
    </section>
  );
}

function FilterSelect({
  label,
  value,
  options,
  onChange,
}: {
  label: string;
  value: string;
  options: string[];
  onChange: (value: string) => void;
}) {
  return (
    <label className="block">
      <span className="mb-1 block text-xs font-medium uppercase tracking-[0.08em] text-[#66768a]">{label}</span>
      <select
        className="h-9 w-full rounded border border-[#cfd8e3] bg-white px-3 text-sm outline-none focus:border-[#0f766e]"
        value={value}
        onChange={(event) => onChange(event.target.value)}
      >
        {options.map((option) => (
          <option key={option} value={option}>
            {option === "all" ? "全部" : option}
          </option>
        ))}
      </select>
    </label>
  );
}

function ReviewDetail({
  item,
  comment,
  pending,
  onCommentChange,
  onAction,
}: {
  item: ReviewItem | null;
  comment: string;
  pending: boolean;
  onCommentChange: (value: string) => void;
  onAction: (action: string) => void;
}) {
  if (!item) {
    return <aside className="bg-[#fbfcfd] p-4 text-sm text-[#66768a]">选择一个审核项查看详情。</aside>;
  }

  return (
    <aside className="bg-[#fbfcfd] p-4">
      <div className="rounded border border-[#d8e0e7] bg-white p-3">
        <div className="flex items-start justify-between gap-3">
          <div className="min-w-0">
            <h4 className="text-sm font-semibold text-[#0d1720]">{item.title}</h4>
            <p className="mt-1 text-xs text-[#66768a]">{item.item_type}</p>
          </div>
          <SeverityBadge severity={item.severity} />
        </div>
        {item.description ? <p className="mt-3 text-sm leading-6 text-[#334155]">{item.description}</p> : null}
        <dl className="mt-3 grid grid-cols-2 gap-2 text-xs text-[#66768a]">
          <div>
            <dt>状态</dt>
            <dd className="mt-1 font-medium text-[#0d1720]">{item.status}</dd>
          </div>
          <div>
            <dt>关联</dt>
            <dd className="mt-1 truncate font-medium text-[#0d1720]">{item.page_id || item.source_id || "-"}</dd>
          </div>
        </dl>
      </div>

      <label className="mt-3 block">
        <span className="mb-1 block text-xs font-medium uppercase tracking-[0.08em] text-[#66768a]">处理备注</span>
        <textarea
          className="min-h-20 w-full resize-y rounded border border-[#cfd8e3] bg-white px-3 py-2 text-sm leading-6 outline-none focus:border-[#0f766e]"
          value={comment}
          onChange={(event) => onCommentChange(event.target.value)}
        />
      </label>

      <div className="mt-3 grid grid-cols-2 gap-2">
        <ActionButton action="accept" icon={Check} label="接受" pending={pending} onAction={onAction} />
        <ActionButton action="reject" icon={X} label="拒绝" pending={pending} onAction={onAction} />
        <ActionButton action="fix" icon={Check} label="修复" pending={pending} onAction={onAction} />
        <ActionButton action="ignore" icon={Eye} label="忽略" pending={pending} onAction={onAction} />
      </div>
    </aside>
  );
}

function ActionButton({
  action,
  icon: Icon,
  label,
  pending,
  onAction,
}: {
  action: string;
  icon: typeof Check;
  label: string;
  pending: boolean;
  onAction: (action: string) => void;
}) {
  return (
    <button
      className="inline-flex h-8 items-center justify-center gap-2 rounded border border-[#cfd8e3] bg-white px-3 text-sm text-[#0d1720] hover:bg-[#f3f6f8] disabled:cursor-not-allowed disabled:opacity-60"
      type="button"
      disabled={pending}
      onClick={() => onAction(action)}
    >
      <Icon className="h-4 w-4" aria-hidden="true" />
      {label}
    </button>
  );
}

function SeverityBadge({ severity }: { severity: string }) {
  const tone =
    severity === "critical"
      ? "border-red-200 bg-red-50 text-red-700"
      : severity === "high"
        ? "border-orange-200 bg-orange-50 text-orange-700"
        : severity === "medium"
          ? "border-amber-200 bg-amber-50 text-amber-700"
          : "border-[#d8e0e7] bg-[#f8fafb] text-[#66768a]";
  return <span className={`rounded border px-2 py-1 text-xs ${tone}`}>{severity}</span>;
}
