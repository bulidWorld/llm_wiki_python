# 5-1 Quality Reliability Architecture

## 模块边界

本 feature 横向增强既有 Parser、LLM Ingest、Task 和 Review 模块，不改变核心业务边界。

## LLM 可靠性

推荐文件：

```text
backend/app/services/llm_gateway.py
backend/app/services/prompt_registry.py
backend/app/models/prompt_run.py
backend/app/schemas/llm_output.py
```

实现要点：

- 每次 LLM 调用记录 prompt_name、prompt_version、model、输入摘要、输出摘要。
- JSON 输出先解析再 Pydantic 校验。
- 可重试错误包括 JSON 格式错误、缺字段、临时网络错误。
- 不可重试错误包括鉴权失败、模型不存在、输入过长且无法裁剪。
- 引用约束失败生成 Review item。

## Parser 可靠性

实现要点：

- ParserRegistry 支持优先级和 fallback。
- PDF 先轻量检测文本层质量。
- 文本层差时切 OCR 或 Docling / MinerU。
- 表格提取保留原始单元格结构和 Markdown 表格。
- 图片 caption 按 sha256 缓存，避免重复调用视觉模型。

## 任务可靠性

增强：

```text
自动重试次数
指数退避
任务超时
任务心跳
错误分类
可恢复状态
```

## 数据建议

可增加：

```text
prompt_runs
parser_runs
asset_caption_cache
```

## 测试建议

- 构造非法 JSON，确认重试。
- 构造缺引用输出，确认 Review item。
- 同一图片重复 caption 只调用一次模型。
- Parser fallback 路径可观测。

