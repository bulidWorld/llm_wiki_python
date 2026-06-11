# 1-4 Wiki Pages Editor Architecture

## 模块边界

Wiki 模块是页面内容的权威存储。LLM Ingest、Search、Graph、Chat 都围绕 wiki_pages 消费数据。

## 后端实现

推荐文件：

```text
backend/app/api/routes/wiki.py
backend/app/models/wiki_page.py
backend/app/schemas/wiki.py
backend/app/services/wiki_service.py
backend/app/utils/markdown.py
```

实现要点：

- 页面路径在同一项目内唯一。
- 保存页面时计算 `content_hash`。
- 更新页面时记录操作日志。
- source_ids 使用数组字段或关联表，第一版可按原计划用 UUID[]。
- frontmatter 存 JSONB，content_md 存正文 Markdown。
- 删除第一版可硬删除；如果需要审计，优先软删除。

## 数据模型

### wiki_pages

```sql
CREATE TABLE wiki_pages (
    id UUID PRIMARY KEY,
    project_id UUID NOT NULL REFERENCES projects(id),
    path TEXT NOT NULL,
    title TEXT NOT NULL,
    page_type VARCHAR(50) NOT NULL,
    content_md TEXT NOT NULL,
    frontmatter JSONB,
    source_ids UUID[],
    content_hash VARCHAR(128),
    created_by VARCHAR(50),
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL
);
```

建议索引：

```sql
CREATE UNIQUE INDEX idx_wiki_pages_project_path ON wiki_pages(project_id, path);
CREATE INDEX idx_wiki_pages_project_type ON wiki_pages(project_id, page_type);
```

## 前端实现

推荐文件：

```text
frontend/src/features/wiki/api.ts
frontend/src/features/wiki/types.ts
frontend/src/features/wiki/wiki-tree.tsx
frontend/src/features/wiki/wiki-editor.tsx
frontend/src/features/wiki/wiki-preview.tsx
frontend/src/features/wiki/wiki-metadata-panel.tsx
```

实现要点：

- 第一版可使用 textarea + react-markdown。
- 后续切换 Milkdown / TipTap。
- 页面树根据 path 分组生成。
- 右侧元数据展示 page_type、source_ids、frontmatter、更新时间。
- 保存成功后刷新详情和列表缓存。

## API

```text
GET    /api/projects/{project_id}/wiki/pages
POST   /api/projects/{project_id}/wiki/pages
GET    /api/wiki/pages/{page_id}
PUT    /api/wiki/pages/{page_id}
DELETE /api/wiki/pages/{page_id}
```

## 事件

页面变更后需要发布领域事件，供后续模块消费：

```text
wiki_page.created
wiki_page.updated
wiki_page.deleted
```

第一版可以在 service 内直接调用索引重建占位，后续改为任务队列。

## 测试建议

- 同项目重复 path 不允许。
- 更新 content_md 后 content_hash 变化。
- Markdown frontmatter 可以正确保存。
- 删除页面后列表不再返回。

