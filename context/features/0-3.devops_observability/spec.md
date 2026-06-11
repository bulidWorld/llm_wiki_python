# 0-3 DevOps Observability

## 目标

搭建本地开发和基础运维能力，包括 Docker Compose、PostgreSQL、Redis、文件存储目录、日志与错误观测，使系统具备持续迭代条件。

## 用户场景

1. 作为开发者，我可以通过 Docker Compose 启动 PostgreSQL、Redis、后端和前端。
2. 作为开发者，我可以在本地看到后端结构化日志。
3. 作为开发者，我可以定位 API 错误、任务错误和数据库连接错误。
4. 作为开发者，我可以清楚知道原始文件、解析结果、Wiki、资产和向量文件的存储位置。

## 功能范围

包含：

- Docker Compose 本地编排。
- PostgreSQL 服务。
- Redis 服务。
- 后端 Dockerfile。
- 前端开发启动说明。
- 本地文件存储目录初始化。
- 统一日志与 request_id。
- 基础错误观测。

暂不包含：

- Kubernetes。
- 生产级监控告警。
- 云对象存储。
- 自动扩缩容。

## 存储目录

```text
storage/
  raw/
  parsed/
  wiki/
  assets/
  vector/
```

## 验收标准

1. `docker compose up` 可以启动数据库、Redis、后端和前端。
2. 后端可以连接 PostgreSQL。
3. 后端可以连接 Redis。
4. 文件存储目录存在且可写。
5. API 日志包含请求路径、状态码、耗时和 request_id。
6. 错误日志包含异常类型和堆栈。

