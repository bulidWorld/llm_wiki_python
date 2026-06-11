# 2-1 Embedding Index Architecture

## 模块边界

Embedding Index 只负责切分、向量生成和向量存储。搜索排序和结果合并由 Hybrid Search 模块负责。

## 技术选型

企业服务端优先：

```text
PostgreSQL + pgvector
```

个人本地版可选：

```text
LanceDB
```

第一版建议使用 PostgreSQL + pgvector，减少基础设施数量。

## 后端实现

推荐文件：

```text
backend/app/models/embedding.py
backend/app/schemas/embedding.py
backend/app/services/chunk_service.py
backend/app/services/embedding_service.py
backend/app/services/vector_store.py
backend/app/workers/tasks/embedding.py
```

实现要点：

- `chunk_service` 输入 WikiPage，输出 chunk 列表。
- `embedding_service` 调用 OpenAI-compatible embedding API。
- `vector_store` 封装 pgvector 写入和删除。
- 页面更新时先删除旧 chunks，再写入新 chunks。
- embedding 维度从配置读取，迁移时与模型保持一致。

## 数据模型

### embeddings

```sql
CREATE TABLE embeddings (
    id UUID PRIMARY KEY,
    project_id UUID NOT NULL REFERENCES projects(id),
    page_id UUID REFERENCES wiki_pages(id),
    source_id UUID REFERENCES sources(id),
    chunk_index INTEGER NOT NULL,
    chunk_text TEXT NOT NULL,
    embedding VECTOR(1536),
    metadata JSONB,
    created_at TIMESTAMP NOT NULL
);
```

建议索引：

```sql
CREATE INDEX idx_embeddings_project_id ON embeddings(project_id);
CREATE INDEX idx_embeddings_page_id ON embeddings(page_id);
```

向量索引根据 pgvector 版本选择 ivfflat 或 hnsw。

## 任务

任务类型：

```text
build_embeddings
rebuild_project_embeddings
```

## API

```text
POST /api/wiki/pages/{page_id}/embeddings/rebuild
POST /api/projects/{project_id}/embeddings/rebuild
```

## 测试建议

- Markdown 标题切分符合预期。
- 空页面不创建 embedding。
- 更新页面会删除旧 chunk。
- fake embedding provider 可用于单元测试。

