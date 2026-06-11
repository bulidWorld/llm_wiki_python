# 0-2 Project Management Architecture

## 模块边界

Project 是系统顶层业务聚合。后续 Source、Wiki、Search、Chat、Graph、Review 都必须归属到一个 project。

## 后端实现

推荐文件：

```text
backend/app/api/routes/projects.py
backend/app/models/project.py
backend/app/schemas/project.py
backend/app/services/project_service.py
backend/app/models/operation_log.py
backend/app/services/operation_log_service.py
```

实现要点：

- API 层只处理请求响应和权限占位。
- Service 层处理项目创建、更新、统计聚合和日志记录。
- 使用 SQLAlchemy / SQLModel 定义模型。
- 所有项目 ID 使用 UUID。
- `created_at` 和 `updated_at` 由后端统一维护。

## 数据模型

### projects

```sql
CREATE TABLE projects (
    id UUID PRIMARY KEY,
    name VARCHAR(200) NOT NULL,
    description TEXT,
    purpose TEXT,
    schema_text TEXT,
    root_path TEXT,
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL
);
```

### operation_logs

```sql
CREATE TABLE operation_logs (
    id UUID PRIMARY KEY,
    project_id UUID,
    user_id UUID,
    action VARCHAR(100) NOT NULL,
    target_type VARCHAR(100),
    target_id UUID,
    detail JSONB,
    created_at TIMESTAMP NOT NULL
);
```

## 前端实现

推荐文件：

```text
frontend/src/features/projects/api.ts
frontend/src/features/projects/types.ts
frontend/src/features/projects/project-list.tsx
frontend/src/features/projects/project-form.tsx
frontend/src/features/projects/project-dashboard.tsx
```

实现要点：

- 使用 TanStack Query 管理项目列表和详情缓存。
- 创建和更新成功后刷新项目列表。
- 项目首页先提供统计占位，后续由 Source、Wiki、Task 模块填充。
- 项目 schema 使用多行文本编辑。

## API

```text
POST /api/projects
GET  /api/projects
GET  /api/projects/{project_id}
PUT  /api/projects/{project_id}
```

## 测试建议

- 创建项目时校验必填字段。
- 更新项目时校验 `updated_at` 变化。
- 项目列表按创建时间倒序。
- 操作日志记录 action、target_type、target_id。

