# 1-1 Source Management Architecture

## 模块边界

Source Management 只负责原始资料元数据和文件保存，不负责解析内容和生成 Wiki。

## 后端实现

推荐文件：

```text
backend/app/api/routes/sources.py
backend/app/models/source.py
backend/app/schemas/source.py
backend/app/services/source_service.py
backend/app/services/file_storage.py
backend/app/utils/hash.py
```

实现要点：

- 上传接口使用 FastAPI `UploadFile`。
- 文件落盘前校验大小和扩展名。
- 保存路径按 project 和 source ID 分层。
- 计算 sha256 后写入数据库。
- 删除使用软删除，状态改为 `deleted`。
- 操作日志记录 upload/delete。

## 数据模型

### sources

```sql
CREATE TABLE sources (
    id UUID PRIMARY KEY,
    project_id UUID NOT NULL REFERENCES projects(id),
    filename VARCHAR(500) NOT NULL,
    original_filename VARCHAR(500) NOT NULL,
    file_type VARCHAR(50) NOT NULL,
    mime_type VARCHAR(100),
    storage_path TEXT NOT NULL,
    sha256 VARCHAR(128) NOT NULL,
    size_bytes BIGINT NOT NULL,
    status VARCHAR(50) NOT NULL,
    parser VARCHAR(100),
    error_message TEXT,
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL
);
```

建议索引：

```sql
CREATE INDEX idx_sources_project_id ON sources(project_id);
CREATE INDEX idx_sources_sha256 ON sources(sha256);
```

## 前端实现

推荐文件：

```text
frontend/src/features/sources/api.ts
frontend/src/features/sources/types.ts
frontend/src/features/sources/source-upload.tsx
frontend/src/features/sources/source-table.tsx
frontend/src/features/sources/source-detail.tsx
```

实现要点：

- 上传控件支持拖拽和文件选择。
- 上传过程中显示进度和错误。
- 资料列表支持状态筛选。
- 删除前需要确认。

## API

```text
POST   /api/projects/{project_id}/sources/upload
GET    /api/projects/{project_id}/sources
GET    /api/sources/{source_id}
DELETE /api/sources/{source_id}
```

## 测试建议

- 上传合法文件成功。
- 上传不支持扩展名失败。
- 超过大小限制失败。
- 同 sha256 文件可以识别。
- 删除后列表默认不展示 deleted。

