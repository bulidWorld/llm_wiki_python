# 2-3 Chat QA Citations

## 目标

实现基于知识库检索的聊天问答，支持流式输出、上下文组装、聊天记录保存和引用溯源。

## 用户场景

1. 作为用户，我可以在项目中创建聊天会话。
2. 作为用户，我可以向知识库提问并获得回答。
3. 作为用户，我可以看到回答引用了哪些 Wiki 页面或原始资料。
4. 作为用户，我可以查看历史会话和消息。
5. 作为用户，我可以通过流式输出更快看到回答。

## 问答流程

```text
用户提问
  ↓
创建 conversation / message
  ↓
调用 search
  ↓
选择 topN 结果
  ↓
按 token budget 组装上下文
  ↓
调用 LLM
  ↓
流式返回答案
  ↓
保存引用
```

## 上下文组成

```text
项目 purpose
相关 Wiki 页面
相关 source 摘要
图片 caption，可选
用户当前问题
历史对话摘要
```

## 上下文控制策略

```text
优先 source 页面
优先高分搜索结果
优先人工审核通过页面
控制总 token
重复内容去重
```

## API 场景

### 创建会话

```http
POST /api/projects/{project_id}/conversations
```

### 获取会话列表

```http
GET /api/projects/{project_id}/conversations
```

### 发送消息

```http
POST /api/conversations/{conversation_id}/messages
```

### 流式聊天

```http
POST /api/conversations/{conversation_id}/messages/stream
```

返回 SSE：

```text
event: token
data: {"text": "知识"}

event: done
data: {"message_id": "uuid"}
```

## 页面场景

Chat 页三栏布局：

```text
左侧：会话列表
中间：聊天窗口
右侧：引用来源 / 检索结果 / 上下文页面
```

## 验收标准

1. 用户可以创建会话。
2. 用户可以发送问题。
3. 系统会检索知识库并组装上下文。
4. LLM 回答可以流式输出。
5. 聊天记录可以保存。
6. 回答带引用。
7. 引用可以跳转 Wiki 页面或 Source。
8. 会话列表可以查看历史记录。

