# 1-3 LLM Ingest

## 目标

实现从解析后的资料到结构化 Wiki 页面草稿的两步 LLM 摄入流程，提升生成稳定性、可调试性和可审核性。

## 用户场景

1. 作为用户，我可以对已解析资料发起 Wiki 生成。
2. 作为用户，我可以看到 LLM 摄入进度和失败原因。
3. 作为系统，我先让 LLM 分析资料，再让 LLM 生成 Wiki 页面。
4. 作为系统，我可以把 LLM 输出的 review items 交给审核模块或暂存。

## 功能范围

包含：

- Step 1 Analysis。
- Step 2 Generation。
- LiteLLM 网关调用。
- Prompt 模板管理初版。
- JSON 输出解析和 Pydantic 校验。
- 生成 source / concept / entity 页面草稿。
- 生成 links 和 review_items。

暂不包含：

- 多模型对比。
- Prompt 版本后台。
- 高级自动重试策略。
- 人工审批流。

## Step 1 Analysis

输入：

```text
项目 purpose
项目 schema
已有 Wiki index
当前 parsed document
图片 caption
表格摘要
```

输出：

```json
{
  "source_summary": "资料摘要",
  "key_entities": [],
  "key_concepts": [],
  "main_claims": [],
  "possible_pages": [],
  "related_existing_pages": [],
  "conflicts": [],
  "knowledge_gaps": [],
  "suggested_review_items": []
}
```

## Step 2 Generation

输入：

```text
Step 1 analysis_json
项目 schema
已有页面列表
原始资料引用
```

输出：

```json
{
  "pages": [
    {
      "path": "wiki/sources/example.md",
      "title": "example.pdf 摘要",
      "page_type": "source",
      "frontmatter": {},
      "content_md": ""
    }
  ],
  "links": [],
  "review_items": []
}
```

## 验收标准

1. 已解析资料可以触发 LLM 摄入。
2. Step 1 输出结构化 analysis JSON。
3. Step 2 输出结构化 pages JSON。
4. 至少可以生成 source 页面。
5. 可以生成 concept / entity 页面。
6. 输出 JSON 校验失败时任务失败并保留错误。
7. 生成内容保留 source 引用。

