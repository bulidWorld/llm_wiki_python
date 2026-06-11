# 2-1 Embedding Index

## 目标

为 Wiki 页面创建可检索的向量索引，使系统具备语义搜索和 Chat 上下文召回能力。

## 用户场景

1. 作为用户，我生成或编辑 Wiki 页面后，系统可以自动更新 embedding。
2. 作为用户，我可以手动重建项目索引。
3. 作为系统，我可以把页面切成 chunks，并保存每个 chunk 的向量。
4. 作为系统，我可以在 embedding 模型切换后重建索引。

## 功能范围

包含：

- Wiki 页面 chunk 切分。
- Embedding 模型调用。
- 向量持久化。
- 页面创建、修改、删除后的索引更新。
- 手动重建索引任务。

暂不包含：

- Rerank。
- 图谱扩展检索。
- 多 embedding 模型并存。
- 非 Wiki 对象的完整索引。

## 切分策略

```text
按标题切分
按段落切分
最大 token 控制
保留页面路径和标题
保留 source_ids
```

chunk 示例：

```json
{
  "page_id": "uuid",
  "chunk_index": 1,
  "title": "向量语义搜索",
  "text": "向量语义搜索是一种...",
  "metadata": {
    "path": "wiki/concepts/vector-search.md",
    "page_type": "concept"
  }
}
```

## 触发时机

```text
新 Wiki 页面生成
Wiki 页面内容修改
Wiki 页面删除
手动重建索引
Embedding 模型切换
```

## 验收标准

1. Wiki 页面生成后可以创建 embedding。
2. Wiki 页面修改后可以重建该页面 embedding。
3. Wiki 页面删除后相关 embedding 被删除。
4. 项目可以手动重建全部索引。
5. chunk metadata 包含 page_id、path、title、page_type。
6. Embedding 失败时任务记录错误。

