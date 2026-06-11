# 3-1 Graph Build Architecture

## 模块边界

Graph Build 负责图谱数据计算和存储。Graph UI 负责可视化交互。Search 可在后续消费图谱分数。

## 后端实现

推荐文件：

```text
backend/app/api/routes/graph.py
backend/app/models/graph_node.py
backend/app/models/graph_edge.py
backend/app/schemas/graph.py
backend/app/services/wikilink_parser.py
backend/app/services/graph_builder.py
backend/app/services/community_service.py
backend/app/workers/tasks/graph.py
```

实现要点：

- 使用 markdown-it-py 或正则解析 `[[page title]]` / `[[path|label]]`。
- GraphBuilder 读取项目下所有 wiki_pages。
- 先构建 NetworkX 图，再写入 graph_nodes 和 graph_edges。
- 重建时使用事务替换当前项目图谱。
- Louvain 社区写入 node metadata 或单独字段。

## 数据模型

### graph_nodes

```sql
CREATE TABLE graph_nodes (
    id UUID PRIMARY KEY,
    project_id UUID NOT NULL REFERENCES projects(id),
    node_type VARCHAR(50) NOT NULL,
    ref_id UUID NOT NULL,
    label TEXT NOT NULL,
    metadata JSONB,
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL
);
```

### graph_edges

```sql
CREATE TABLE graph_edges (
    id UUID PRIMARY KEY,
    project_id UUID NOT NULL REFERENCES projects(id),
    source_node_id UUID NOT NULL REFERENCES graph_nodes(id),
    target_node_id UUID NOT NULL REFERENCES graph_nodes(id),
    edge_type VARCHAR(50) NOT NULL,
    weight FLOAT NOT NULL,
    signals JSONB,
    created_at TIMESTAMP NOT NULL
);
```

signals 示例：

```json
{
  "direct_link": 1,
  "source_overlap": 2,
  "adamic_adar": 0.42,
  "type_affinity": 1
}
```

## API

```text
GET  /api/projects/{project_id}/graph
GET  /api/graph/nodes/{node_id}/neighbors
POST /api/projects/{project_id}/graph/rebuild
```

## 测试建议

- wikilink 解析覆盖标题、路径和 alias。
- source_ids 重叠会产生边。
- 相同 page_type 产生轻微权重。
- 重建图谱不会残留旧边。

