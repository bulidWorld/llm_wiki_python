# 2-2 Hybrid Search Architecture

## 模块边界

Hybrid Search 负责检索、合并、排序和结果格式化。Embedding Index 提供向量数据，Wiki 模块提供页面详情。

## 后端实现

推荐文件：

```text
backend/app/api/routes/search.py
backend/app/schemas/search.py
backend/app/services/search_service.py
backend/app/services/keyword_search.py
backend/app/services/vector_search.py
backend/app/services/search_ranking.py
```

实现要点：

- 关键词搜索使用 PostgreSQL Full Text Search。
- 向量搜索使用 pgvector 距离查询。
- 混合搜索分别取 topK 后合并。
- 合并时按 page_id 去重，保留最佳 snippet 和综合分。
- 第一版使用简单归一化分数，后续引入 rerank。

## 排序策略

第一版：

```text
hybrid_score = keyword_score * 0.5 + vector_score * 0.5
```

后续增强：

```text
final_score =
  keyword_score * 0.3
+ vector_score * 0.4
+ graph_score * 0.2
+ review_score * 0.1
```

## API

```text
POST /api/projects/{project_id}/search
```

## 前端实现

推荐文件：

```text
frontend/src/features/search/api.ts
frontend/src/features/search/types.ts
frontend/src/features/search/search-page.tsx
frontend/src/features/search/search-results.tsx
frontend/src/features/search/search-mode-control.tsx
```

实现要点：

- 搜索模式使用 segmented control。
- 结果列表展示标题、路径、摘要和类型。
- 点击结果进入 Wiki 页面。
- loading、empty、error 状态完整。

## 测试建议

- keyword 模式不会调用 embedding provider。
- vector 模式会调用 query embedding。
- hybrid 模式按 page_id 去重。
- limit 参数生效。
- 搜索结果只返回当前项目内容。

