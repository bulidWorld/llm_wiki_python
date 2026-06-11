# 4-3 Auth Permissions Audit Architecture

## 模块边界

Auth 负责身份认证，Permission 负责授权判断，Audit 负责操作日志。业务模块通过依赖注入或 service 调用完成权限和审计。

## 技术选型

可选：

```text
Authlib
fastapi-users
自研 JWT + passlib
```

第一版可使用 JWT + password hash，后续扩展 OIDC / SSO。

## 后端实现

推荐文件：

```text
backend/app/api/routes/auth.py
backend/app/api/routes/members.py
backend/app/models/user.py
backend/app/models/project_member.py
backend/app/schemas/auth.py
backend/app/schemas/member.py
backend/app/services/auth_service.py
backend/app/services/permission_service.py
backend/app/services/audit_service.py
backend/app/dependencies/auth.py
```

实现要点：

- 密码只保存 hash。
- JWT 包含 user_id、过期时间和基本身份信息。
- API 依赖中解析当前用户。
- Project 级 API 统一检查 project membership。
- 权限检查按 action 映射角色。
- operation_logs 复用阶段 0 数据表。

## 数据模型

### users

```sql
CREATE TABLE users (
    id UUID PRIMARY KEY,
    username VARCHAR(100) NOT NULL UNIQUE,
    email VARCHAR(200) UNIQUE,
    password_hash TEXT NOT NULL,
    status VARCHAR(50) NOT NULL,
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL
);
```

### project_members

```sql
CREATE TABLE project_members (
    id UUID PRIMARY KEY,
    project_id UUID NOT NULL REFERENCES projects(id),
    user_id UUID NOT NULL REFERENCES users(id),
    role VARCHAR(50) NOT NULL,
    created_at TIMESTAMP NOT NULL
);
```

建议唯一约束：

```sql
CREATE UNIQUE INDEX idx_project_members_unique ON project_members(project_id, user_id);
```

## 前端实现

推荐文件：

```text
frontend/src/features/auth/api.ts
frontend/src/features/auth/login-page.tsx
frontend/src/features/auth/auth-store.ts
frontend/src/features/members/member-page.tsx
frontend/src/features/audit/audit-log-page.tsx
```

实现要点：

- token 存储策略需要兼顾安全和开发便利。
- 路由进入项目页前检查登录状态。
- 无权限显示明确错误。
- 成员管理页面仅 project_owner/admin 可见。

## 测试建议

- 密码错误登录失败。
- 无 token 请求受保护 API 失败。
- viewer 编辑 Wiki 被拒绝。
- project_owner 可以添加成员。
- 审计日志包含 user_id、project_id、action。

