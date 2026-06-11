export type MessageCitation = {
  id: string;
  message_id: string;
  page_id: string | null;
  source_id: string | null;
  quote: string | null;
  citation_metadata: {
    title?: string;
    path?: string;
    score?: number;
    page_type?: string;
  } | null;
};

export type ChatMessage = {
  id: string;
  conversation_id: string;
  role: "user" | "assistant" | string;
  content: string;
  message_metadata: Record<string, unknown> | null;
  created_at: string;
  citations: MessageCitation[];
};

export type Conversation = {
  id: string;
  project_id: string;
  title: string | null;
  created_at: string;
  updated_at: string;
  messages: ChatMessage[];
};

export type ChatResponse = {
  conversation: Conversation;
  user_message: ChatMessage;
  assistant_message: ChatMessage;
};
