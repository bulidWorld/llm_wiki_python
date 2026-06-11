# 4-2 MCP Server Architecture

## 模块边界

MCP Server 是系统能力的 Agent 接入层。它调用既有 service，不直接访问数据库。

## 技术选型

推荐：

```text
FastMCP
```

## 后端实现

推荐文件：

```text
backend/app/mcp/server.py
backend/app/mcp/tools/projects.py
backend/app/mcp/tools/search.py
backend/app/mcp/tools/wiki.py
backend/app/mcp/tools/sources.py
backend/app/mcp/tools/graph.py
backend/app/mcp/tools/review.py
backend/app/mcp/auth.py
```

实现要点：

- MCP tool 调用 ProjectService、SearchService、WikiService 等业务服务。
- 权限检查复用 Auth / Permission 模块。
- 每个工具定义清晰输入 schema 和输出 schema。
- 对外输出避免泄露内部堆栈。
- 所有调用写 operation_logs，action 前缀可用 `mcp.`。

## 工具到服务映射

```text
list_projects       -> ProjectService.list_projects
search_wiki         -> SearchService.search
read_wiki_page      -> WikiService.get_page
list_sources        -> SourceService.list_sources
get_graph           -> GraphService.get_project_graph
get_node_neighbors  -> GraphService.get_neighbors
list_review_items   -> ReviewService.list_items
trigger_ingest      -> IngestService.enqueue_source_ingest
```

## 安全

- MCP 访问需要 token 或本地可信配置。
- 所有 project_id 必须做权限校验。
- 限制工具返回内容长度。
- 对触发型工具做速率限制和审计。

## 测试建议

- 使用 MCP 测试客户端调用每个工具。
- 无权限 project_id 返回拒绝。
- search_wiki 返回结果与 REST search 一致。
- trigger_ingest 创建 task。

