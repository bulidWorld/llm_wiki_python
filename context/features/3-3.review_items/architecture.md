# 3-3 Review Items Architecture

## 模块边界

Review 模块负责审核项的存储、查询和状态流转。审核项来源可以是 LLM Ingest、Graph Build、Deep Research 或人工创建。

## 后端实现

推荐文件：

```text
backend/app/api/routes/review.py
backend/app/models/review_item.py
backend/app/schemas/review.py
backend/app/services/review_service.py
```

实现要点：

- ReviewItem 创建接口供内部 service 调用。
- action 接口统一校验状态流转。
- suggestion 使用 JSONB 存储修复建议、合并目标、来源证据等。
- action comment 写入 operation_logs 或 review action history。
- 第一版可只记录最新状态，后续增加 review_item_actions 表。

## 数据模型

### review_items

```sql
CREATE TABLE review_items (
    id UUID PRIMARY KEY,
    project_id UUID NOT NULL REFERENCES projects(id),
    page_id UUID REFERENCES wiki_pages(id),
    source_id UUID REFERENCES sources(id),
    item_type VARCHAR(100) NOT NULL,
    title TEXT NOT NULL,
    description TEXT,
    severity VARCHAR(50) NOT NULL,
    status VARCHAR(50) NOT NULL,
    suggestion JSONB,
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL
);
```

建议索引：

```sql
CREATE INDEX idx_review_items_project_id ON review_items(project_id);
CREATE INDEX idx_review_items_status ON review_items(status);
CREATE INDEX idx_review_items_type ON review_items(item_type);
```

## 前端实现

推荐文件：

```text
frontend/src/features/review/api.ts
frontend/src/features/review/types.ts
frontend/src/features/review/review-page.tsx
frontend/src/features/review/review-table.tsx
frontend/src/features/review/review-detail-panel.tsx
```

实现要点：

- 列表优先展示 open 和 high/critical。
- 详情展示关联页面、source 和 suggestion。
- 操作按钮使用明确状态反馈。

## API

```text
GET  /api/projects/{project_id}/review-items
POST /api/review-items/{item_id}/action
```

## 测试建议

- 创建审核项默认 open。
- action 会更新状态和 updated_at。
- 非法 action 返回参数错误。
- 不同项目之间数据隔离。

