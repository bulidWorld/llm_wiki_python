# 3-1 Graph Build

## 目标

基于 Wiki 页面、来源关系和链接关系构建知识图谱，并计算四信号边权重与社区发现结果。

## 用户场景

1. 作为用户，我可以手动重建项目知识图谱。
2. 作为系统，我可以解析 Wiki 页面中的 `[[wikilink]]`。
3. 作为系统，我可以根据来源重叠、共同邻居和类型亲和建立边。
4. 作为系统，我可以执行 Louvain 社区发现。

## 节点类型

第一版：

```text
wiki_page
source
```

后续扩展：

```text
concept
entity
topic
image
```

## 边类型

```text
direct_link
source_overlap
semantic_related
same_type
generated_relation
```

## 四信号边权重

```text
edge_weight =
  direct_link_score * 3.0
+ source_overlap_score * 4.0
+ adamic_adar_score * 1.5
+ type_affinity_score * 1.0
```

## 构建流程

```text
触发 rebuild graph
  ↓
读取所有 wiki_pages
  ↓
解析 [[wikilink]]
  ↓
读取 source_ids
  ↓
创建节点
  ↓
计算直接链接边
  ↓
计算来源重叠边
  ↓
计算 Adamic-Adar
  ↓
计算类型亲和
  ↓
保存 graph_edges
  ↓
执行 Louvain 社区检测
  ↓
保存社区结果
```

## API 场景

```http
GET /api/projects/{project_id}/graph
GET /api/graph/nodes/{node_id}/neighbors
POST /api/projects/{project_id}/graph/rebuild
```

## 验收标准

1. 可以解析 Wiki 页面中的 `[[wikilink]]`。
2. 可以生成 graph_nodes。
3. 可以生成 graph_edges。
4. 可以计算四信号边权重。
5. 可以执行 Louvain 社区检测。
6. 可以查询节点邻居。
7. 图谱可以手动重建。

