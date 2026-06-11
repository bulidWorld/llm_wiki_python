# 4-4 Enterprise Deploy

## 目标

完善企业部署能力，使系统可以通过 Docker Compose 运行完整服务，并支持 Worker 横向扩展、MinIO 文件存储和 Nginx 反向代理。

## 用户场景

1. 作为运维人员，我可以通过 Docker Compose 部署完整服务。
2. 作为运维人员，我可以配置 MinIO / S3 / OSS 作为文件存储。
3. 作为运维人员，我可以横向扩展 Worker。
4. 作为运维人员，我可以通过 Nginx 统一暴露前端和 API。

## 企业部署架构

```text
Nginx
  ↓
Frontend
  ↓
FastAPI API
  ↓
Postgres / Redis
  ↓
Celery Worker
  ↓
MinIO / S3 / OSS
```

## 功能范围

包含：

- 完整 Docker Compose。
- Worker 服务。
- MinIO 服务。
- Nginx 配置。
- 环境变量模板。
- 文件存储后端抽象。

暂不包含：

- Kubernetes Helm Chart。
- 高可用数据库。
- 企业 SSO。
- 多租户计费。

## 验收标准

1. Docker Compose 可以部署完整服务。
2. Worker 可以横向扩展。
3. 文件可以存储到 MinIO。
4. Nginx 可以代理前端和 API。
5. 环境变量模板完整。
6. 服务重启后数据不丢失。

