# 4-1 Deep Research Architecture

## 模块边界

Deep Research 负责外部研究编排。它不重新实现资料管理、解析或 Wiki 生成，而是复用 Source、Parser、LLM Ingest、Review 和 Task。

## 技术选型

```text
搜索 API：Tavily / SerpApi / SearXNG
网页抓取：Playwright
正文提取：trafilatura / readability-lxml
LLM 总结：LiteLLM
任务队列：Celery
资料入库：复用 Source / Ingest 流程
```

## 后端实现

推荐文件：

```text
backend/app/api/routes/research.py
backend/app/models/research_task.py
backend/app/schemas/research.py
backend/app/services/research_service.py
backend/app/services/web_search_provider.py
backend/app/services/web_fetcher.py
backend/app/services/content_extractor.py
backend/app/workers/tasks/research.py
```

实现要点：

- Search provider 抽象外部搜索 API。
- Web fetcher 使用 Playwright 抓取动态页面。
- Content extractor 负责正文、标题、发布时间、作者和 canonical URL。
- 创建 external source 时记录 URL、抓取时间和来源元数据。
- 抓取失败不应中断整个 research task，单条失败写入 result。
- 研究产物默认进入 Review，而不是直接覆盖已有页面。

## 数据模型

### research_tasks

```sql
CREATE TABLE research_tasks (
    id UUID PRIMARY KEY,
    project_id UUID NOT NULL REFERENCES projects(id),
    title TEXT NOT NULL,
    query TEXT NOT NULL,
    status VARCHAR(50) NOT NULL,
    result JSONB,
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL
);
```

## API

```text
POST /api/projects/{project_id}/research-tasks
GET  /api/projects/{project_id}/research-tasks
GET  /api/research-tasks/{task_id}
POST /api/research-tasks/{task_id}/run
```

## 测试建议

- fake search provider 返回固定网页列表。
- 抓取失败时任务仍可部分成功。
- external source 可以追溯原始 URL。
- research task 完成后创建 review item。

