# 0-3 DevOps Observability Architecture

## Docker Compose

推荐服务：

```text
postgres
redis
backend
frontend
```

后续企业化阶段再加入：

```text
worker
minio
nginx
```

## 后端容器

推荐文件：

```text
backend/Dockerfile
backend/pyproject.toml
docker-compose.yml
.env.example
```

实现要点：

- 后端镜像安装 Python 依赖。
- 开发环境使用 Uvicorn reload。
- 数据库连接串通过环境变量注入。
- `storage/` 作为 volume 挂载。

## 数据库迁移

推荐引入 Alembic：

```text
backend/alembic/
backend/alembic.ini
backend/app/db/base.py
backend/app/db/session.py
```

实现要点：

- 所有模型集中导入到 migration metadata。
- 本地开发允许手动执行 migration。
- CI 阶段再加入自动迁移检查。

## 日志与观测

推荐文件：

```text
backend/app/core/logging.py
backend/app/middleware/request_id.py
backend/app/middleware/access_log.py
```

日志字段：

```text
timestamp
level
request_id
method
path
status_code
duration_ms
module
message
exception
```

## 错误格式

```json
{
  "code": "VALIDATION_ERROR",
  "message": "请求参数不合法",
  "detail": {},
  "request_id": "uuid"
}
```

## 测试建议

- Compose 启动后健康检查通过。
- 后端启动时数据库不可用会输出清晰错误。
- 所有 API 响应带 request_id。

