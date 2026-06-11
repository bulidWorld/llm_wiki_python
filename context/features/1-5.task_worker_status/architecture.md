# 1-5 Task Worker Status Architecture

## 模块边界

Task 模块提供统一异步任务抽象。业务模块负责任务处理逻辑，Task 模块负责状态持久化、查询和取消标记。

## 后端实现

推荐文件：

```text
backend/app/models/task.py
backend/app/schemas/task.py
backend/app/services/task_service.py
backend/app/api/routes/tasks.py
backend/app/workers/celery_app.py
backend/app/workers/registry.py
```

实现要点：

- 第一版使用 Celery + Redis。
- API 创建任务后提交 Celery job。
- Worker 执行中定期更新 progress 和 message。
- 失败时捕获异常并写入 error_message。
- `cancelled` 第一版可作为软标记，长任务主动检查。

## 数据模型

### tasks

```sql
CREATE TABLE tasks (
    id UUID PRIMARY KEY,
    project_id UUID REFERENCES projects(id),
    source_id UUID REFERENCES sources(id),
    task_type VARCHAR(100) NOT NULL,
    status VARCHAR(50) NOT NULL,
    progress INTEGER DEFAULT 0,
    message TEXT,
    result JSONB,
    error_message TEXT,
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL
);
```

建议索引：

```sql
CREATE INDEX idx_tasks_project_id ON tasks(project_id);
CREATE INDEX idx_tasks_source_id ON tasks(source_id);
CREATE INDEX idx_tasks_status ON tasks(status);
```

## Worker 设计

任务处理器接口：

```text
TaskHandler.handle(task_id, payload)
```

注册表：

```text
parse_source -> parse_service
ingest_source -> ingest_service
generate_wiki -> wiki_service
extract_images -> asset_service
```

## 前端实现

推荐文件：

```text
frontend/src/features/tasks/api.ts
frontend/src/features/tasks/types.ts
frontend/src/features/tasks/task-status-badge.tsx
frontend/src/features/tasks/task-list.tsx
```

实现要点：

- 使用短轮询获取任务状态，后续可升级 SSE / WebSocket。
- 状态 badge 颜色稳定区分 pending、running、success、failed。
- 失败任务展示 error_message。

## API

```text
GET  /api/projects/{project_id}/tasks
GET  /api/tasks/{task_id}
POST /api/tasks/{task_id}/cancel
```

## 测试建议

- 任务创建默认 pending。
- Worker 开始后变 running。
- 成功路径更新 result。
- 失败路径保留异常信息。
- 同一 source 可查询最近任务。

