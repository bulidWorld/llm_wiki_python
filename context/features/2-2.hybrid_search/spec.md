# 2-2 Hybrid Search

## 目标

实现关键词搜索、向量语义搜索和混合检索，让用户可以从知识库中快速找到相关 Wiki 页面。

## 用户场景

1. 作为用户，我可以输入关键词搜索 Wiki 页面。
2. 作为用户，我可以使用语义搜索查找表达不同但含义相关的内容。
3. 作为用户，我可以选择关键词、向量或混合模式。
4. 作为用户，我可以从搜索结果跳转到对应 Wiki 页面。

## 检索对象

第一版重点：

```text
Wiki 页面
```

后续扩展：

```text
原始资料摘要
图片 caption
表格内容
聊天记录
```

## 检索流程

```text
用户输入 query
  ↓
关键词检索 topK
  ↓
向量检索 topK
  ↓
合并去重
  ↓
按分数排序
  ↓
返回结果
```

## API 场景

```http
POST /api/projects/{project_id}/search
```

请求：

```json
{
  "query": "什么是向量语义搜索？",
  "mode": "hybrid",
  "limit": 10
}
```

mode 可选：

```text
keyword
vector
hybrid
```

返回：

```json
{
  "results": [
    {
      "type": "wiki_page",
      "page_id": "uuid",
      "title": "向量语义搜索",
      "path": "wiki/concepts/vector-search.md",
      "snippet": "向量语义搜索是一种...",
      "score": 0.91
    }
  ]
}
```

## 页面场景

搜索页包含：

- 搜索框。
- 搜索模式选择：关键词 / 向量 / 混合。
- 结果列表。
- 结果类型筛选。
- 点击跳转 Wiki 页面。

## 验收标准

1. 用户可以关键词搜索 Wiki 页面。
2. 用户可以向量搜索 Wiki 页面。
3. 混合搜索可以合并并去重结果。
4. 搜索结果包含 title、path、snippet、score。
5. 搜索结果可以跳转对应页面。
6. 空 query 返回参数错误。

