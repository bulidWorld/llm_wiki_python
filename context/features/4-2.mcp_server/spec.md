# 4-2 MCP Server

## 目标

提供 MCP Server，让外部 AI Agent 可以安全访问知识库的项目、搜索、Wiki 页面、资料、图谱和审核项。

## 用户场景

1. 作为外部 AI Agent，我可以列出可访问的项目。
2. 作为外部 AI Agent，我可以搜索某个项目的 Wiki。
3. 作为外部 AI Agent，我可以读取 Wiki 页面内容。
4. 作为外部 AI Agent，我可以查看资料列表、图谱和审核项。
5. 作为外部 AI Agent，我可以触发资料摄入任务。

## 典型调用方

```text
Claude Desktop
Cursor
Codex
自研 Agent
运维助手
问题单助手
```

## MCP 工具

```text
list_projects
search_wiki
read_wiki_page
list_sources
get_graph
get_node_neighbors
list_review_items
trigger_ingest
```

## 工具示例

### search_wiki

输入：

```json
{
  "project_id": "uuid",
  "query": "知识图谱怎么构建？",
  "limit": 5
}
```

输出：

```json
{
  "results": [
    {
      "title": "知识图谱构建",
      "path": "wiki/concepts/knowledge-graph.md",
      "snippet": "知识图谱由节点和边组成..."
    }
  ]
}
```

## 验收标准

1. MCP Client 可以连接 MCP Server。
2. `list_projects` 可以返回项目列表。
3. `search_wiki` 可以复用系统搜索能力。
4. `read_wiki_page` 可以返回页面内容。
5. MCP 调用会记录操作日志。
6. MCP 调用遵守权限控制。
7. 错误返回对 Agent 可理解。

