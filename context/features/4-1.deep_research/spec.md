# 4-1 Deep Research

## 目标

基于已有知识库自动发现知识空白、冲突观点和薄弱页面，并通过联网搜索与网页抓取补充外部资料，最终复用 Source / Parser / LLM Ingest 流程生成补充 Wiki 页面。

## 用户场景

1. 作为用户，我可以围绕某个主题发起 Deep Research。
2. 作为用户，我可以查看研究任务状态和抓取结果。
3. 作为系统，我可以根据知识空白生成搜索 query。
4. 作为系统，我可以抓取网页、清洗正文、创建 external source。
5. 作为系统，我可以把外部资料进入现有摄入流程并生成 Review item。

## 发现对象

```text
知识空白
冲突观点
薄弱页面
缺少来源的页面
跨社区惊奇连接
需要补充调研的问题
```

## 流程

```text
用户选择主题 / 系统自动发现空白
  ↓
生成搜索 query
  ↓
调用搜索 API
  ↓
抓取网页内容
  ↓
正文清洗
  ↓
创建 external source
  ↓
进入文档解析和 LLM ingest 流程
  ↓
生成补充 Wiki 页面
  ↓
生成 Review item
```

## API 场景

```http
POST /api/projects/{project_id}/research-tasks
GET  /api/projects/{project_id}/research-tasks
GET  /api/research-tasks/{task_id}
POST /api/research-tasks/{task_id}/run
```

## 验收标准

1. 用户可以创建 research task。
2. 用户可以运行 research task。
3. 系统可以调用搜索 API 获取候选网页。
4. 系统可以抓取网页正文。
5. 抓取内容可以保存为 external source。
6. external source 可以复用解析和 LLM 摄入流程。
7. 研究结果生成 Review item。
8. 失败任务保留错误信息。

