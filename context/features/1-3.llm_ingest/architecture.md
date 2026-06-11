# 1-3 LLM Ingest Architecture

## 模块边界

LLM Ingest 负责生成结构化页面候选，不负责页面编辑 UI，也不负责最终审核流。

## 后端实现

推荐文件：

```text
backend/app/services/llm_gateway.py
backend/app/services/ingest_service.py
backend/app/prompts/ingest_analysis.md
backend/app/prompts/ingest_generation.md
backend/app/schemas/ingest.py
backend/app/workers/tasks/ingest.py
```

实现要点：

- 使用 LiteLLM 统一调用 OpenAI-compatible 模型。
- Prompt 输入必须包含项目 purpose 和 schema_text。
- Step 1 和 Step 2 输出都用 Pydantic 校验。
- LLM 原始响应、解析后 JSON、错误信息写入 task result 或专用日志。
- 长文档先截断或摘要，后续优化为分块摄入。
- 生成页面时调用 Wiki Service，而不是直接写表。

## 数据流

```text
Source
  ↓
ParsedDocument
  ↓
IngestAnalysis
  ↓
IngestGeneration
  ↓
WikiPage[]
  ↓
ReviewItem[]
```

## 任务类型

```text
ingest_source
generate_wiki
```

任务进度建议：

```text
10 读取资料
30 完成 Step 1 Analysis
70 完成 Step 2 Generation
90 保存 Wiki 页面
100 完成
```

## Schema

核心 Pydantic 类型：

```text
IngestAnalysisResult
GeneratedWikiPage
IngestGenerationResult
GeneratedReviewItem
```

## API

```text
POST /api/sources/{source_id}/ingest
GET  /api/tasks/{task_id}
```

## 测试建议

- 使用 fake LLM 响应覆盖成功路径。
- 使用非法 JSON 覆盖校验失败。
- 使用缺少 sources 的页面覆盖引用约束。
- 生成重复 path 时需要有冲突处理策略。

