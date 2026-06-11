# 5-2 Search Performance Architecture

## 模块边界

本 feature 增强 Search、Embedding、Graph、Task 和前端列表/图谱性能。

## 搜索增强

推荐文件：

```text
backend/app/services/search_ranking.py
backend/app/services/rerank_service.py
backend/app/services/graph_expansion_search.py
backend/app/models/search_profile.py
```

实现要点：

- Search profile 保存 keyword/vector/graph/review 权重。
- RerankService 抽象 bge-reranker、Jina reranker 或 LLM rerank。
- 图谱扩展检索基于 top results 找邻居页面并加权。
- 人工审核通过页面获得正向加权；存在 high/critical open review 的页面降权。

## 批处理与缓存

Embedding：

- 多 chunk 批量请求 embedding API。
- 按 content_hash 判断是否需要重建。

LLM：

- 对稳定输入做请求缓存。
- 缓存 key 包含 model、prompt_version、input_hash。

任务：

- 不同任务类型配置并发和速率限制。
- 大文件解析按页或分块推进 progress。

## 图谱性能

策略：

- 页面更新后只更新相关节点和边。
- 大图谱 API 支持最小权重过滤。
- 前端默认只展示高权重骨架图。
- 节点过多时按社区聚合。

## 前端性能

推荐：

```text
虚拟列表
懒加载详情
图谱过滤防抖
Web Worker 布局
```

## 测试建议

- 批量 embedding 调用次数小于 chunk 数。
- 权重配置变化影响排序。
- rerank provider 失败时 fallback 到原始排序。
- 大列表滚动不卡顿。

