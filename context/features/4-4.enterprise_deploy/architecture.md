# 4-4 Enterprise Deploy Architecture

## Compose 服务

推荐服务：

```text
nginx
frontend
backend
worker
postgres
redis
minio
```

## 推荐文件

```text
docker-compose.yml
docker-compose.enterprise.yml
deploy/nginx.conf
backend/Dockerfile
frontend/Dockerfile
.env.example
```

## 文件存储抽象

推荐接口：

```text
FileStorage.save(path, bytes)
FileStorage.open(path)
FileStorage.delete(path)
FileStorage.exists(path)
FileStorage.url(path)
```

实现：

```text
LocalFileStorage
S3FileStorage
MinIOFileStorage
```

## Worker 横向扩展

Celery Worker 从 Redis 队列取任务。不同任务可后续拆队列：

```text
parse
llm
embedding
graph
research
```

第一版可以单队列，企业部署时允许增加 worker 副本数。

## Nginx

职责：

- 静态前端托管或代理 Next.js。
- `/api` 代理到 FastAPI。
- `/mcp` 或 MCP 端口代理，视部署方式而定。
- 上传大小限制。
- 超时配置适配长任务和 SSE。

## 数据持久化

Compose volume：

```text
postgres_data
redis_data
minio_data
storage_data
```

## 测试建议

- Compose 全量启动后 health check 通过。
- 上传文件落到 MinIO bucket。
- worker 副本数增加后任务仍只执行一次。
- Nginx 上传大文件限制与后端配置一致。

