# 2-3 Chat QA Citations Architecture

## 模块边界

Chat 模块消费 Search、Wiki、Source 和 LLM Gateway。它不直接实现底层检索算法。

## 后端实现

推荐文件：

```text
backend/app/api/routes/chat.py
backend/app/models/conversation.py
backend/app/models/message.py
backend/app/models/message_citation.py
backend/app/schemas/chat.py
backend/app/services/chat_service.py
backend/app/services/context_builder.py
backend/app/services/citation_service.py
```

实现要点：

- 用户消息先落库，再调用 LLM。
- Search 返回结果交给 context_builder 控制 token。
- LLM 流式响应通过 SSE 返回。
- 助手消息完成后落库。
- 引用来自被选入上下文的 Wiki 页面和 Source。
- SSE 断开时需要保留可诊断日志。

## 数据模型

### conversations

```sql
CREATE TABLE conversations (
    id UUID PRIMARY KEY,
    project_id UUID NOT NULL REFERENCES projects(id),
    title TEXT,
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL
);
```

### messages

```sql
CREATE TABLE messages (
    id UUID PRIMARY KEY,
    conversation_id UUID NOT NULL REFERENCES conversations(id),
    role VARCHAR(50) NOT NULL,
    content TEXT NOT NULL,
    metadata JSONB,
    created_at TIMESTAMP NOT NULL
);
```

### message_citations

```sql
CREATE TABLE message_citations (
    id UUID PRIMARY KEY,
    message_id UUID NOT NULL REFERENCES messages(id),
    page_id UUID REFERENCES wiki_pages(id),
    source_id UUID REFERENCES sources(id),
    quote TEXT,
    metadata JSONB
);
```

## 前端实现

推荐文件：

```text
frontend/src/features/chat/api.ts
frontend/src/features/chat/types.ts
frontend/src/features/chat/chat-page.tsx
frontend/src/features/chat/conversation-list.tsx
frontend/src/features/chat/message-list.tsx
frontend/src/features/chat/message-composer.tsx
frontend/src/features/chat/citation-panel.tsx
```

实现要点：

- SSE 客户端逐 token 追加助手消息。
- 右侧 citation panel 展示来源标题、路径、quote。
- 会话列表按更新时间倒序。
- 空会话提供输入框，不做营销式 landing。

## API

```text
POST /api/projects/{project_id}/conversations
GET  /api/projects/{project_id}/conversations
GET  /api/conversations/{conversation_id}
POST /api/conversations/{conversation_id}/messages
POST /api/conversations/{conversation_id}/messages/stream
```

## 测试建议

- fake search + fake LLM 覆盖完整问答。
- token budget 超限时会裁剪上下文。
- citations 与助手消息正确关联。
- SSE done 事件包含 message_id。

