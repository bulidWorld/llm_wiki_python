# 1-1 Source Management

## 目标

实现原始资料上传、保存、列表、详情和删除能力，为文档解析与 LLM 摄入提供输入。

## 用户场景

1. 作为用户，我可以在项目中上传 PDF、Word、Excel、Markdown、文本、HTML 或图片资料。
2. 作为用户，我可以查看项目下的资料列表、文件类型、大小、状态和上传时间。
3. 作为用户，我可以查看单个资料的详情和当前处理状态。
4. 作为用户，我可以删除不再需要的资料。
5. 作为系统，我可以通过 sha256 识别重复文件。

## 支持文件类型

第一版支持：

```text
.pdf
.docx
.xlsx
.md
.txt
.html
.png
.jpg
.jpeg
```

后续扩展：

```text
.pptx
.csv
.epub
网页 URL
```

## 状态流转

```text
uploaded
  ↓
parsing
  ↓
parsed
  ↓
ingesting
  ↓
done
```

异常状态：

```text
failed
deleted
```

## API 场景

### 上传文件

```http
POST /api/projects/{project_id}/sources/upload
Content-Type: multipart/form-data
```

返回：

```json
{
  "source_id": "uuid",
  "filename": "example.pdf",
  "status": "uploaded"
}
```

### 获取资料列表

```http
GET /api/projects/{project_id}/sources
```

### 获取资料详情

```http
GET /api/sources/{source_id}
```

### 删除资料

```http
DELETE /api/sources/{source_id}
```

## 页面场景

资料管理页显示：

- 文件名。
- 文件类型。
- 文件大小。
- 状态。
- 上传时间。
- 解析器。
- 操作：解析、摄入、删除。

## 验收标准

1. 用户可以上传支持类型的文件。
2. 系统会保存原始文件到 `storage/raw/`。
3. 系统会记录文件 sha256、大小、mime type。
4. 用户可以查看项目资料列表。
5. 用户可以查看资料详情。
6. 用户可以删除资料。
7. 重复上传同一文件时可以被识别。
8. 上传失败时返回清晰错误。

