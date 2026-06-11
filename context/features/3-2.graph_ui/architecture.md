# 3-2 Graph UI Architecture

## 模块边界

Graph UI 消费 Graph API，不在前端重新计算图谱。前端只负责布局、过滤、交互和局部可视化状态。

## 技术选型

推荐：

```text
sigma.js
```

可选：

```text
cytoscape.js
```

## 前端实现

推荐文件：

```text
frontend/src/features/graph/api.ts
frontend/src/features/graph/types.ts
frontend/src/features/graph/graph-page.tsx
frontend/src/features/graph/graph-canvas.tsx
frontend/src/features/graph/graph-filters.tsx
frontend/src/features/graph/node-detail-panel.tsx
```

实现要点：

- Graph API 数据转换为 sigma.js graph 数据结构。
- 社区 ID 映射为稳定颜色。
- 过滤器只改变可见节点和边，不修改原始数据。
- 点击节点后调用 neighbors API 或从本地图中过滤邻居。
- 节点详情面板展示 label、type、community、关联 page/source。

## API 消费

```text
GET /api/projects/{project_id}/graph
GET /api/graph/nodes/{node_id}/neighbors
```

## 性能策略

第一版：

- 项目图谱整体加载。
- 前端过滤。

后续优化：

- 后端分页或子图查询。
- 大节点聚合。
- Web Worker 布局计算。

## 测试建议

- 空图谱显示 empty 状态。
- 节点点击后详情面板更新。
- 类型过滤会隐藏不匹配节点。
- 权重过滤会隐藏低权重边。

