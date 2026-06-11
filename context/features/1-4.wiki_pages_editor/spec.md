# 1-4 Wiki Pages Editor

## 目标

实现 Wiki 页面列表、详情、查看、编辑、删除和基础溯源能力，让 LLM 生成内容可以被用户阅读和修订。

## 用户场景

1. 作为用户，我可以查看项目内的 Wiki 页面树或页面列表。
2. 作为用户，我可以打开页面查看 Markdown 渲染结果。
3. 作为用户，我可以编辑 Markdown 内容并保存。
4. 作为用户，我可以看到页面的类型、路径、来源资料和 frontmatter。
5. 作为用户，我可以删除不需要的页面。

## Wiki 页面类型

| 类型 | 说明 |
| --- | --- |
| source | 原始资料摘要 |
| concept | 概念、理论、技术点 |
| entity | 人物、组织、系统、产品 |
| synthesis | 多资料综合分析 |
| comparison | 对比页面 |
| note | 人工补充笔记 |

## 页面布局

```text
左侧：Wiki 树
中间：Markdown 编辑器
右侧：预览 / 元数据 / 来源
```

## Frontmatter 示例

```markdown
---
type: concept
title: 向量语义搜索
sources:
  - source_id: xxx
confidence: medium
created_by: llm
---

# 向量语义搜索

向量语义搜索是一种基于 embedding 的检索方式。
```

## API 场景

```http
GET /api/projects/{project_id}/wiki/pages
GET /api/wiki/pages/{page_id}
PUT /api/wiki/pages/{page_id}
DELETE /api/wiki/pages/{page_id}
```

更新请求：

```json
{
  "title": "向量语义搜索",
  "content_md": "# 向量语义搜索\n..."
}
```

## 验收标准

1. 用户可以查看 Wiki 页面列表。
2. 用户可以查看页面详情。
3. 用户可以编辑页面 Markdown。
4. 用户可以预览页面 Markdown。
5. 页面保留 source_ids 和 frontmatter。
6. 页面修改后 content_hash 会更新。
7. 页面删除后搜索索引和图谱后续可以感知变更。

