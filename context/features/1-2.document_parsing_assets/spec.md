# 1-2 Document Parsing Assets

## 目标

将原始资料解析为统一的 `ParsedDocument`，并提取文本、Markdown、表格和图片资产，为 LLM 摄入和 Wiki 生成提供结构化输入。

## 用户场景

1. 作为用户，我可以对上传后的资料发起解析。
2. 作为用户，我可以看到资料解析状态和错误信息。
3. 作为系统，我可以从 PDF、DOCX、XLSX、MD、HTML、图片中提取可处理内容。
4. 作为系统，我可以保存图片资产并生成 caption，供后续搜索和问答使用。

## 功能范围

包含：

- Parser 统一接口。
- PDF 普通解析。
- DOCX 解析。
- XLSX 表格解析。
- Markdown / TXT 读取。
- HTML 正文提取。
- 图片保存和基础元数据提取。
- 图片 caption 调用占位或可配置视觉模型。
- 解析结果持久化。

暂不包含：

- 复杂 PDF 全量优化。
- OCR 强依赖。
- 表格高级语义理解。
- 多栏论文深度优化。

## 统一输出

```python
class ParsedDocument(BaseModel):
    title: str | None
    text: str
    markdown: str
    pages: list[ParsedPage]
    tables: list[ParsedTable]
    images: list[ParsedImage]
    metadata: dict
```

## Parser 策略

| 文件类型 | Parser |
| --- | --- |
| PDF | PyMuPDF，后续可接 Docling / MinerU |
| Word | python-docx，后续可接 Docling |
| Excel | pandas + openpyxl |
| Markdown | 直接读取 |
| TXT | 直接读取 |
| HTML | trafilatura / BeautifulSoup |
| 图片 | OCR + 视觉模型描述，可先保留占位 |

## 流程

```text
source uploaded
  ↓
创建 parse_source task
  ↓
Worker 获取文件
  ↓
根据 file_type 选择 parser
  ↓
输出 ParsedDocument
  ↓
保存 parsed_documents
  ↓
保存 image_assets
  ↓
更新 source.status = parsed
```

## 验收标准

1. 可以解析 PDF、DOCX、MD。
2. 可以解析 XLSX 的表格内容。
3. 可以读取 HTML 正文。
4. 解析结果保存到数据库。
5. 图片资产保存到 `storage/assets/`。
6. 解析失败时 source 状态变为 failed 并保存错误。
7. Parser 输出结构统一。

