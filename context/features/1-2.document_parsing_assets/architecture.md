# 1-2 Document Parsing Assets Architecture

## 模块边界

本模块负责把 Source 转换为 ParsedDocument，并提取 image_assets。它不直接调用 Wiki 生成逻辑。

## 后端实现

推荐文件：

```text
backend/app/parsers/base.py
backend/app/parsers/pdf_parser.py
backend/app/parsers/docx_parser.py
backend/app/parsers/xlsx_parser.py
backend/app/parsers/markdown_parser.py
backend/app/parsers/html_parser.py
backend/app/services/parse_service.py
backend/app/services/asset_service.py
backend/app/models/parsed_document.py
backend/app/models/image_asset.py
```

实现要点：

- `BaseParser` 定义 `supports(file_type)` 和 `parse(path)`。
- `ParserRegistry` 根据 file_type 选择 parser。
- 解析服务负责更新 source 状态。
- 图片提取后按 project/source 分目录保存。
- caption 支持可选模型；未配置时保存空 caption 或基础说明。
- 大文件解析必须放到 worker，不阻塞 API 请求。

## 数据模型

### parsed_documents

```sql
CREATE TABLE parsed_documents (
    id UUID PRIMARY KEY,
    project_id UUID NOT NULL REFERENCES projects(id),
    source_id UUID NOT NULL REFERENCES sources(id),
    title TEXT,
    text_content TEXT,
    markdown_content TEXT,
    metadata JSONB,
    parser VARCHAR(100),
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL
);
```

### image_assets

```sql
CREATE TABLE image_assets (
    id UUID PRIMARY KEY,
    project_id UUID NOT NULL REFERENCES projects(id),
    source_id UUID REFERENCES sources(id),
    file_path TEXT NOT NULL,
    page_no INTEGER,
    sha256 VARCHAR(128) NOT NULL,
    width INTEGER,
    height INTEGER,
    caption TEXT,
    caption_model VARCHAR(100),
    metadata JSONB,
    created_at TIMESTAMP NOT NULL
);
```

## 任务集成

任务类型：

```text
parse_source
extract_images
```

任务状态更新：

```text
pending -> running -> success
pending -> running -> failed
```

## API

解析可以通过任务接口触发：

```text
POST /api/sources/{source_id}/parse
GET  /api/sources/{source_id}/parsed-document
GET  /api/sources/{source_id}/image-assets
```

## 测试建议

- 每个 parser 准备最小 fixture。
- Parser 不应直接写数据库。
- 解析失败需要保留原始 source。
- 图片 sha256 相同可以复用 caption 缓存。

