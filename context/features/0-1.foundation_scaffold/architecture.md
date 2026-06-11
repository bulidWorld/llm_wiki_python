# 0-1 Foundation Scaffold Architecture

## 模块边界

本 feature 提供基础运行时，不承载具体业务逻辑。

推荐目录：

```text
frontend/
  src/
    app/
    components/
    features/
    lib/
    stores/
    types/

backend/
  app/
    main.py
    api/
    core/
    db/
    models/
    schemas/
    services/
    workers/
    utils/
```

## 后端实现

核心文件：

```text
backend/app/main.py
backend/app/core/config.py
backend/app/core/logging.py
backend/app/core/errors.py
backend/app/api/router.py
backend/app/api/routes/health.py
```

实现要点：

- 使用 FastAPI 创建应用实例。
- 使用 `pydantic-settings` 管理环境变量。
- 所有 API 使用 `/api` 前缀。
- 统一注册异常处理器，返回 `{code, message, detail, request_id}`。
- 日志输出包含时间、级别、模块、request_id、错误堆栈。
- CORS 配置从环境变量读取，开发环境允许前端本地地址。

## 前端实现

核心文件：

```text
frontend/src/lib/api.ts
frontend/src/app/page.tsx
frontend/src/components/app-shell.tsx
```

实现要点：

- 使用 TypeScript 定义 API 响应类型。
- API Base URL 从环境变量读取。
- 使用 TanStack Query 封装健康检查请求。
- 首页显示最小可用的系统入口和后端连接状态。

## 配置项

后端配置建议包含：

```text
APP_NAME
APP_VERSION
ENV
DATABASE_URL
REDIS_URL
STORAGE_ROOT
LLM_API_KEY
EMBEDDING_API_KEY
MAX_UPLOAD_SIZE_MB
ALLOWED_FILE_TYPES
WORKER_CONCURRENCY
LOG_LEVEL
CORS_ORIGINS
```

## API

```text
GET /api/health
GET /api/version
```

## 测试建议

- 后端单元测试覆盖配置加载和健康检查。
- 前端测试覆盖 API Base URL 拼接和健康检查状态展示。
- 本地启动脚本需要在 README 中说明。

