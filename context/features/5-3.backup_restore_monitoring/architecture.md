# 5-3 Backup Restore Monitoring Architecture

## 模块边界

Backup/Restore 负责数据迁移和灾备。Monitoring 负责暴露运行指标，不改变业务流程。

## 导出格式

推荐项目归档结构：

```text
project-export.zip
  manifest.json
  wiki/
    sources/
    concepts/
    entities/
  sources/
    metadata.json
    raw/
  assets/
  graph/
    nodes.json
    edges.json
  review_items.json
```

`manifest.json` 包含：

```text
export_version
project metadata
created_at
app_version
counts
```

## 后端实现

推荐文件：

```text
backend/app/api/routes/export.py
backend/app/api/routes/monitoring.py
backend/app/services/export_service.py
backend/app/services/import_service.py
backend/app/services/backup_service.py
backend/app/services/metrics_service.py
backend/app/workers/tasks/export.py
```

实现要点：

- 大项目导出走异步任务。
- Markdown 导出保留 frontmatter。
- Obsidian Vault 导出使用 wiki path 和 wikilink。
- 导入时先校验 manifest 版本。
- 导入可以选择新建项目，避免覆盖现有项目。

## 备份

数据库：

```text
pg_dump
pg_restore
```

文件存储：

```text
本地 storage 打包
MinIO bucket mirror
```

## 监控

第一版可提供 JSON 指标接口：

```text
GET /api/admin/metrics
```

后续可扩展 Prometheus：

```text
GET /metrics
```

## API

```text
POST /api/projects/{project_id}/export
POST /api/projects/import
GET  /api/admin/metrics
```

## 测试建议

- 导出的 Markdown 可直接打开。
- 导入归档后页面数量一致。
- manifest 版本不兼容时拒绝导入。
- metrics 接口包含任务和 API 基础指标。

