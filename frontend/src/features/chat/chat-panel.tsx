"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { MessageSquare, Plus, Send } from "lucide-react";
import { FormEvent, useEffect, useMemo, useState } from "react";
import { askConversation, createConversation, getConversation, listConversations } from "./api";
import { ChatMessage, Conversation, MessageCitation } from "./types";

export function ChatPanel({ projectId }: { projectId: string }) {
  const queryClient = useQueryClient();
  const [selectedConversationId, setSelectedConversationId] = useState<string | null>(null);
  const [draft, setDraft] = useState("");
  const [activeCitationMessageId, setActiveCitationMessageId] = useState<string | null>(null);

  const conversationsQuery = useQuery({
    queryKey: ["conversations", projectId],
    queryFn: () => listConversations(projectId),
  });

  const conversations = conversationsQuery.data ?? [];
  const selectedConversation = useMemo(
    () =>
      conversations.find((conversation) => conversation.id === selectedConversationId) ??
      conversations[0] ??
      null,
    [conversations, selectedConversationId],
  );

  const conversationQuery = useQuery({
    queryKey: ["conversation", selectedConversation?.id],
    queryFn: () => getConversation(selectedConversation!.id),
    enabled: Boolean(selectedConversation?.id),
  });

  useEffect(() => {
    setSelectedConversationId(null);
    setDraft("");
    setActiveCitationMessageId(null);
  }, [projectId]);

  const createMutation = useMutation({
    mutationFn: () => createConversation(projectId),
    onSuccess: (conversation) => {
      queryClient.invalidateQueries({ queryKey: ["conversations", projectId] });
      setSelectedConversationId(conversation.id);
      setActiveCitationMessageId(null);
    },
  });

  const askMutation = useMutation({
    mutationFn: async (content: string) => {
      let conversation = selectedConversation;
      if (!conversation) {
        conversation = await createConversation(projectId, content.slice(0, 80));
        setSelectedConversationId(conversation.id);
      }
      return askConversation(conversation.id, content);
    },
    onSuccess: (response) => {
      queryClient.invalidateQueries({ queryKey: ["conversations", projectId] });
      queryClient.setQueryData(["conversation", response.conversation.id], response.conversation);
      setSelectedConversationId(response.conversation.id);
      setActiveCitationMessageId(response.assistant_message.id);
      setDraft("");
    },
  });

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const content = draft.trim();
    if (!content) {
      return;
    }
    askMutation.mutate(content);
  }

  const hydratedConversation = conversationQuery.data ?? selectedConversation;
  const messages = hydratedConversation?.messages ?? [];
  const citationMessage =
    messages.find((message) => message.id === activeCitationMessageId) ??
    [...messages].reverse().find((message) => message.citations.length > 0) ??
    null;
  const citations = citationMessage?.citations ?? [];

  const error =
    askMutation.error instanceof Error
      ? askMutation.error.message
      : createMutation.error instanceof Error
        ? createMutation.error.message
        : conversationQuery.error instanceof Error
          ? conversationQuery.error.message
          : null;

  return (
    <section className="overflow-hidden rounded border border-[#d8e0e7] bg-white">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#e1e7ee] px-4 py-3">
        <div>
          <h3 className="text-sm font-semibold text-[#0d1720]">问答</h3>
          <p className="mt-0.5 text-xs text-[#66768a]">基于搜索结果回答，并保存引用来源。</p>
        </div>
        <button
          className="inline-flex h-8 items-center gap-2 rounded border border-[#cfd8e3] px-3 text-sm text-[#0d1720] hover:bg-[#f3f6f8] disabled:cursor-not-allowed disabled:opacity-60"
          type="button"
          disabled={createMutation.isPending}
          onClick={() => createMutation.mutate()}
        >
          <Plus className="h-4 w-4" aria-hidden="true" />
          新会话
        </button>
      </div>

      {error ? <p className="border-b border-[#e1e7ee] bg-[#fff1f2] px-4 py-2 text-sm text-red-700">{error}</p> : null}

      <div className="grid min-h-[520px] grid-cols-1 lg:grid-cols-[220px_minmax(0,1fr)_280px]">
        <ConversationList
          conversations={conversations}
          loading={conversationsQuery.isLoading}
          selectedConversation={hydratedConversation}
          onSelect={(conversation) => {
            setSelectedConversationId(conversation.id);
            setActiveCitationMessageId(null);
          }}
        />

        <div className="flex min-w-0 flex-col border-t border-[#e1e7ee] lg:border-l lg:border-t-0">
          <MessageList
            messages={messages}
            loading={conversationQuery.isLoading}
            activeCitationMessageId={activeCitationMessageId}
            onShowCitations={setActiveCitationMessageId}
          />
          <form className="border-t border-[#e1e7ee] p-3" onSubmit={handleSubmit}>
            <div className="grid gap-2 sm:grid-cols-[minmax(0,1fr)_auto]">
              <textarea
                className="min-h-20 resize-y rounded border border-[#cfd8e3] px-3 py-2 text-sm leading-6 outline-none focus:border-[#0f766e]"
                placeholder="向当前知识库提问"
                value={draft}
                onChange={(event) => setDraft(event.target.value)}
              />
              <button
                className="inline-flex h-10 items-center justify-center gap-2 rounded bg-[#0f766e] px-4 text-sm font-medium text-white hover:bg-[#0d665f] disabled:cursor-not-allowed disabled:opacity-60 sm:self-end"
                type="submit"
                disabled={askMutation.isPending || !draft.trim()}
              >
                <Send className="h-4 w-4" aria-hidden="true" />
                {askMutation.isPending ? "生成中" : "发送"}
              </button>
            </div>
          </form>
        </div>

        <CitationPanel citations={citations} />
      </div>
    </section>
  );
}

function ConversationList({
  conversations,
  loading,
  selectedConversation,
  onSelect,
}: {
  conversations: Conversation[];
  loading: boolean;
  selectedConversation: Conversation | null;
  onSelect: (conversation: Conversation) => void;
}) {
  return (
    <aside className="border-t border-[#e1e7ee] bg-[#fbfcfd] p-2 lg:border-t-0">
      {loading ? (
        <p className="p-3 text-sm text-[#66768a]">正在加载会话</p>
      ) : conversations.length === 0 ? (
        <div className="flex min-h-32 flex-col items-center justify-center text-center text-sm text-[#66768a]">
          <MessageSquare className="mb-2 h-6 w-6 text-[#2563eb]" aria-hidden="true" />
          暂无会话。
        </div>
      ) : (
        <div className="space-y-1">
          {conversations.map((conversation) => (
            <button
              className={`w-full rounded px-3 py-2 text-left text-sm ${
                selectedConversation?.id === conversation.id
                  ? "bg-[#e7f1ff] text-[#123b70]"
                  : "text-[#1b2733] hover:bg-white"
              }`}
              key={conversation.id}
              type="button"
              onClick={() => onSelect(conversation)}
            >
              <span className="block truncate font-medium">{conversation.title || "新会话"}</span>
              <span className="mt-1 block text-xs text-[#66768a]">{formatDate(conversation.updated_at)}</span>
            </button>
          ))}
        </div>
      )}
    </aside>
  );
}

function MessageList({
  messages,
  loading,
  activeCitationMessageId,
  onShowCitations,
}: {
  messages: ChatMessage[];
  loading: boolean;
  activeCitationMessageId: string | null;
  onShowCitations: (messageId: string) => void;
}) {
  if (loading) {
    return <div className="flex flex-1 items-center justify-center text-sm text-[#66768a]">正在加载消息</div>;
  }

  if (messages.length === 0) {
    return <div className="flex flex-1 items-center justify-center text-sm text-[#66768a]">开始一个问题。</div>;
  }

  return (
    <div className="flex-1 space-y-3 overflow-auto p-4">
      {messages.map((message) => {
        const isUser = message.role === "user";
        return (
          <article className={`flex ${isUser ? "justify-end" : "justify-start"}`} key={message.id}>
            <div
              className={`max-w-[85%] rounded border px-3 py-2 text-sm leading-6 ${
                isUser
                  ? "border-[#0f766e] bg-[#0f766e] text-white"
                  : "border-[#d8e0e7] bg-[#f8fafb] text-[#0d1720]"
              }`}
            >
              <div className="whitespace-pre-wrap">{message.content}</div>
              {message.citations.length > 0 ? (
                <button
                  className={`mt-2 rounded border px-2 py-1 text-xs ${
                    activeCitationMessageId === message.id
                      ? "border-[#2563eb] bg-[#e7f1ff] text-[#123b70]"
                      : "border-[#cfd8e3] bg-white text-[#0d1720]"
                  }`}
                  type="button"
                  onClick={() => onShowCitations(message.id)}
                >
                  {message.citations.length} 条引用
                </button>
              ) : null}
            </div>
          </article>
        );
      })}
    </div>
  );
}

function CitationPanel({ citations }: { citations: MessageCitation[] }) {
  return (
    <aside className="border-t border-[#e1e7ee] bg-[#fbfcfd] p-3 lg:border-l lg:border-t-0">
      <h4 className="text-xs font-semibold uppercase tracking-[0.08em] text-[#66768a]">引用</h4>
      {citations.length === 0 ? (
        <p className="mt-3 text-sm text-[#66768a]">暂无引用。</p>
      ) : (
        <div className="mt-3 space-y-3">
          {citations.map((citation) => (
            <article className="rounded border border-[#d8e0e7] bg-white p-3" key={citation.id}>
              <h5 className="line-clamp-2 text-sm font-semibold text-[#0d1720]">
                {citation.citation_metadata?.title || citation.page_id || "来源"}
              </h5>
              <p className="mt-1 break-words text-xs text-[#66768a]">{citation.citation_metadata?.path}</p>
              {citation.quote ? (
                <p className="mt-2 line-clamp-4 text-sm leading-6 text-[#334155]">{citation.quote}</p>
              ) : null}
            </article>
          ))}
        </div>
      )}
    </aside>
  );
}

function formatDate(value: string) {
  return new Intl.DateTimeFormat("zh-CN", {
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  }).format(new Date(value));
}
