# Feature Completion History

更新时间：2026-06-12

## 记录口径

- 以 `context/features/*` 文件夹作为最小记录单元。
- `已完成`：该 feature 的主要后端、前端入口、基础验证已落地，当前可用。
- `部分完成`：已有代码实现，但还缺该 feature 目录规划中的关键能力。
- `未开始`：尚未进入实现。

## 已完成

### `0-1.foundation_scaffold`

完成内容：

- FastAPI 后端应用骨架。
- Next.js + React + TypeScript 前端骨架。
- 后端配置模块：`backend/app/core/config.py`。
- 后端日志模块：`backend/app/core/logging.py`。
- 统一异常返回：`backend/app/core/errors.py`。
- request id / access log middleware。
- API 路由聚合。
- 健康检查接口：`GET /api/health`。
- 版本接口：`GET /api/version`。
- 前端 API client 和 QueryProvider。

验证：

- 后端测试覆盖 health check。
- 前端构建通过。

### `0-2.project_management`

完成内容：

- 项目数据模型：`projects`。
- 操作日志数据模型：`operation_logs`。
- 项目创建、列表、详情、更新 API。
- 项目 Service 层。
- 创建和更新项目时记录 operation log。
- 前端项目侧边栏。
- 项目详情工作区。
- 新建项目弹窗。
- 编辑项目弹窗。
- 项目统计占位并已接入资料数量、Wiki 页面数量、运行中任务数量。
- 修复项目列表点击误触发编辑的问题。

已实现 API：

- `POST /api/projects`
- `GET /api/projects`
- `GET /api/projects/{project_id}`
- `PUT /api/projects/{project_id}`

验证：

- 后端测试覆盖创建和列表。
- 前端构建通过。

### `1-1.source_management`

完成内容：

- Source 数据模型：`sources`。
- 文件上传接口。
- 原始文件保存到 `storage/raw/`。
- 文件类型校验。
- 文件大小限制。
- sha256 计算。
- 重复文件识别。
- 资料列表接口。
- 资料详情接口。
- 资料软删除。
- 上传/删除操作日志。
- 前端资料上传、刷新、列表、状态展示、删除。
- 删除资料前确认。
- 切换项目时清理旧资料预览和提示状态。
- 资料操作按钮按行 busy，不再锁住整张表。

已实现 API：

- `POST /api/projects/{project_id}/sources/upload`
- `GET /api/projects/{project_id}/sources`
- `GET /api/sources/{source_id}`
- `DELETE /api/sources/{source_id}`

验证：

- 后端测试覆盖上传、列表、删除、重复文件识别、不支持类型拒绝。
- 前端构建通过。

## 部分完成

### `0-3.devops_observability`

已完成内容：

- `docker-compose.yml`。
- `backend/Dockerfile`。
- `frontend/Dockerfile`。
- `.env.example`。
- 生产部署 Compose：`docker-compose.prod.yml`。
- 一键部署脚本：`scripts/deploy.sh`。
- Docker 构建忽略文件：`.dockerignore`、`backend/.dockerignore`、`frontend/.dockerignore`。
- storage 目录结构。
- README 本地启动说明。
- README 一键部署说明和常用运维命令。
- 结构化日志。
- request id。
- 统一错误响应。
- 前后端服务可绑定 `0.0.0.0`。

待完成内容：

- Docker Compose 实机启动验证。
- Alembic migration 正式接入。
- Redis 运行时连接检查。
- 更完整的监控指标。
- CI/CD。

当前状态：部分完成。

### `1-2.document_parsing_assets`

已完成内容：

- `ParsedDocument` 数据模型：`parsed_documents`。
- Parser 统一接口和 registry。
- Markdown / TXT 解析。
- HTML 正文提取。
- DOCX 解析。
- XLSX 解析。
- PDF 文本层解析。
- PDF 空文本层时调用外部API。
- 图片文件基础占位解析。
- 解析接口。
- 解析结果查看接口。
- 解析成功后更新 source 状态为 `parsed`。
- 解析失败时更新 source 状态为 `failed` 并保存错误。
- 前端资料解析按钮。
- 前端解析结果预览。

已实现 API：

- `POST /api/sources/{source_id}/parse`
- `GET /api/sources/{source_id}/parsed-document`

待完成内容：

- `image_assets` 数据表。
- PDF / Word / HTML 中图片提取。
- 图片 caption 生成。
- 图片 caption 缓存。
- 表格更完整的结构化元数据。
- OCR 解析质量评估和人工校正 UI。

当前状态：部分完成。

### `1-3.llm_ingest`

已完成内容：

- 已实现从已解析资料生成 `source` Wiki 页面的确定性模板生成器。
- 已实现 `POST /api/sources/{source_id}/generate-source-page`。
- 生成页面会保留 source 引用。
- 生成后 source 状态更新为 `done`。

待完成内容：

- LiteLLM 网关。
- Step 1 Analysis。
- Step 2 Generation。
- 结构化 JSON 输出校验。
- Prompt 模板。
- LLM review items 输出。
- concept / entity / synthesis 自动生成。

当前状态：部分完成，尚未达到该 feature 文件夹完整目标。

### `1-4.wiki_pages_editor`

已完成内容：

- WikiPage 数据模型：`wiki_pages`。
- Wiki 页面创建、列表、详情、更新、删除 API。
- 页面 path 在项目内唯一。
- 保存时计算 `content_hash`。
- 页面 source_ids / frontmatter 持久化。
- 从解析资料生成 source 页面。
- 前端 Wiki 页面列表。
- 前端 Wiki Markdown 编辑器。
- 前端 Wiki 新建、保存、删除。
- Wiki 删除前确认。
- Wiki 新建可取消。
- 切换项目时清理 Wiki 选中和新建状态。
- 后台 refetch 不覆盖正在编辑的草稿。

已实现 API：

- `GET /api/projects/{project_id}/wiki/pages`
- `POST /api/projects/{project_id}/wiki/pages`
- `GET /api/wiki/pages/{page_id}`
- `PUT /api/wiki/pages/{page_id}`
- `DELETE /api/wiki/pages/{page_id}`
- `POST /api/sources/{source_id}/generate-source-page`

待完成内容：

- Markdown 渲染预览。
- Wiki 树形路径视图增强。
- 右侧元数据 / 来源面板。
- 页面删除后的搜索索引、图谱事件联动。
- 更完整的溯源 UI。

当前状态：部分完成，核心 CRUD 已可用。

### `1-5.task_worker_status`

已完成内容：

- Task 数据模型：`tasks`。
- Task Schema / Service 层。
- 任务状态：`pending`、`running`、`success`、`failed`、`cancelled`。
- 任务类型：`parse_source`、`ingest_source`、`generate_wiki`、`extract_images`。
- 任务创建、列表、详情、取消 API。
- 轻量后台任务 runner。
- Worker handler registry。
- 解析资料异步任务入口。
- 生成 source Wiki 页面异步任务入口。
- Worker 成功后保存 result。
- Worker 失败后保存 error_message。
- 项目统计接入运行中任务数量。
- 前端最近任务列表。
- 前端任务状态 badge、进度条、取消按钮。
- 前端资料列表展示关联任务状态。
- 前端解析 / Wiki 生成按钮切换为任务提交并短轮询刷新。

已实现 API：

- `GET /api/projects/{project_id}/tasks`
- `GET /api/tasks/{task_id}`
- `POST /api/tasks/{task_id}/cancel`
- `POST /api/sources/{source_id}/parse-task`
- `POST /api/sources/{source_id}/generate-source-page-task`

待完成内容：

- Celery + Redis 正式接入。
- 独立 Worker 从队列领取并执行 pending 任务。
- Worker 进程重启后的任务恢复 / 重试策略。
- 前端任务 query key 按参数区分，避免不同 limit 的缓存互相覆盖。
- 长任务更细粒度进度更新。
- 更完整的软取消检查点。

说明：

- 当前第一版使用 FastAPI `BackgroundTasks` + 本地 runner，可直接在本地开发环境运行。
- 已保留 `workers/registry.py` / `workers/celery_app.py` 边界，后续可替换为 Celery + Redis 调度。
- `cancelled` 当前为软取消，长任务通过 handler 主动检查取消状态。

验证：

- 后端测试覆盖任务创建、Worker 成功、Worker 失败保存错误、取消任务、运行中任务统计。
- 前端构建通过。

当前状态：部分完成，第一版本地任务链路已可用，正式队列 Worker 尚未完成。

### `2-1.embedding_index`

已完成内容：

- `Embedding` 数据模型：`embeddings`。
- Markdown 标题 / 段落 chunk 切分。
- chunk metadata 保存 `page_id`、`path`、`title`、`page_type`、`source_ids`。
- 本地确定性 embedding provider，便于离线开发和测试。
- OpenAI-compatible embedding endpoint 配置入口。
- 向量 JSON 持久化和 `VectorStore` 边界。
- Wiki 页面创建后自动创建 embedding。
- Wiki 页面内容 / 标题 / 路径 / 类型 / source_ids 更新后自动重建 embedding。
- Wiki 页面删除前自动删除相关 embedding。
- 手动重建单页索引 API。
- 手动重建项目索引 API。
- 页面 / 项目索引重建任务入口。
- Worker handler 支持 `build_embeddings` 和 `rebuild_project_embeddings`。

已实现 API：

- `GET /api/wiki/pages/{page_id}/embeddings`
- `POST /api/wiki/pages/{page_id}/embeddings/rebuild`
- `POST /api/wiki/pages/{page_id}/embeddings/rebuild-task`
- `POST /api/projects/{project_id}/embeddings/rebuild`
- `POST /api/projects/{project_id}/embeddings/rebuild-task`

待完成内容：

- PostgreSQL + pgvector 正式向量列和 ANN 索引。
- Embedding 批处理限流 / 重试。
- 多 embedding 模型并存和模型切换迁移策略。
- 更准确的 token-based chunk 大小控制。

验证：

- 后端测试覆盖 Wiki 创建 / 更新 / 删除索引联动、项目重建索引、Worker 重建单页索引。
- 前端构建通过。

当前状态：部分完成，本地可用索引链路已落地，生产级 pgvector 索引尚未完成。

### `2-2.hybrid_search`

已完成内容：

- 关键词搜索 Wiki 页面。
- 向量搜索 Wiki 页面。
- 混合搜索合并、去重、排序。
- 搜索结果包含 title、path、snippet、score、page_type、chunk_index。
- 空 query 通过请求校验拒绝。
- 前端搜索面板。
- 搜索模式切换：混合 / 关键词 / 向量。
- 搜索结果可定位并打开 Wiki 页面。
- 前端项目索引重建任务按钮。

已实现 API：

- `POST /api/projects/{project_id}/search`

待完成内容：

- PostgreSQL FTS / trigram 关键词索引。
- Rerank。
- 结果类型筛选。
- 高亮命中词。
- 独立搜索页和 URL 状态。
- 非 Wiki 对象检索。

验证：

- 后端测试覆盖关键词 / 向量 / 混合搜索。
- 前端构建通过。

当前状态：部分完成，Wiki 搜索第一版可用。

### `2-3.chat_qa_citations`

已完成内容：

- `Conversation` 数据模型：`conversations`。
- `Message` 数据模型：`messages`。
- `MessageCitation` 数据模型：`message_citations`。
- 会话创建、列表、详情 API。
- 发送消息 API。
- SSE 流式消息 API。
- 用户消息先落库，助手消息和引用随后保存。
- 基于 Hybrid Search 的上下文组装。
- 上下文按字符预算裁剪。
- 本地确定性回答生成器，便于离线开发和测试。
- 助手回答关联 Wiki 引用。
- 引用 metadata 保存 title、path、score、page_type。
- 前端问答面板。
- 前端会话列表、消息窗口、引用面板。

已实现 API：

- `POST /api/projects/{project_id}/conversations`
- `GET /api/projects/{project_id}/conversations`
- `GET /api/conversations/{conversation_id}`
- `POST /api/conversations/{conversation_id}/messages`
- `POST /api/conversations/{conversation_id}/messages/stream`

待完成内容：

- LiteLLM / LLM Gateway 正式接入。
- 前端 SSE token 级流式显示。
- 历史对话摘要。
- 更准确的 token budget 控制。
- Source 摘要、图片 caption、表格内容纳入上下文。
- 引用跳转到具体 Wiki 页面位置。

验证：

- 后端测试覆盖会话创建、问答消息保存、引用保存、会话历史读取、SSE token/done 事件。
- 前端构建通过。

当前状态：部分完成，检索式问答和引用保存第一版可用。

### `3-1.graph_build`

已完成内容：

- `GraphNode` 数据模型：`graph_nodes`。
- `GraphEdge` 数据模型：`graph_edges`。
- Wikilink 解析：支持 `[[title]]` 和 `[[path|alias]]`。
- Wiki 页面节点生成。
- Source 节点生成。
- Wiki 直接链接边生成。
- Wiki 与 Source 来源边生成。
- source_ids 重叠边生成。
- 相同 page_type 亲和边生成。
- 边 signals 保存 `direct_link`、`source_overlap`、`type_affinity`。
- 边权重按信号加权合并。
- 连通分量 community_id 写入节点 metadata。
- 项目图谱查询 API。
- 节点邻居查询 API。
- 项目图谱手动重建 API。
- Wiki 页面创建 / 更新 / 删除后自动重建项目图谱。
- 前端图谱摘要面板。
- 前端节点、边、社区数量展示。
- 前端节点邻居查看。

已实现 API：

- `GET /api/projects/{project_id}/graph`
- `POST /api/projects/{project_id}/graph/rebuild`
- `GET /api/graph/nodes/{node_id}/neighbors`

待完成内容：

- Adamic-Adar 共同邻居信号。
- semantic_related 边。
- generated_relation 边。
- Louvain 社区发现。
- 大图增量更新。
- 独立图谱 worker 任务。

验证：

- 后端测试覆盖 wikilink 解析、source 重叠、同类型亲和、邻居查询、重建清理旧边。
- 前端构建通过。

当前状态：部分完成，知识图谱构建第一版可用。

### `3-2.graph_ui`

已完成内容：

- 前端图谱 SVG 画布。
- 节点按 community_id 稳定配色。
- 节点搜索。
- 节点类型过滤。
- 最小边权重过滤。
- 点击节点显示详情。
- 点击 Wiki 节点可定位 Wiki 页面。
- 选中节点邻居高亮。
- 右侧邻居列表。
- 空图谱 / 加载状态展示。

待完成内容：

- sigma.js / cytoscape.js 级别的大图交互。
- 拖拽、缩放、平移。
- 后端子图查询。
- 大图布局 Web Worker。
- Source 节点跳转资料详情。

验证：

- 前端构建通过。

当前状态：部分完成，轻量图谱可视化第一版可用。

### `3-3.review_items`

已完成内容：

- `ReviewItem` 数据模型：`review_items`。
- 审核项创建 API。
- 审核项列表 API。
- 审核项详情 API。
- 审核项按类型、严重程度、状态筛选。
- 审核动作 API：accept、reject、fix、ignore、merge。
- 审核动作更新状态：accepted、rejected、fixed、ignored、merged。
- 审核动作 comment 写入 suggestion.last_action。
- 审核项可关联 Wiki 页面或 Source。
- 跨项目关联引用校验。
- 创建和处理动作记录 operation log。
- 前端审核队列面板。
- 前端筛选控件。
- 前端审核项详情面板。
- 前端处理动作按钮。
- 前端手动创建审核项入口。

已实现 API：

- `POST /api/projects/{project_id}/review-items`
- `GET /api/projects/{project_id}/review-items`
- `GET /api/review-items/{item_id}`
- `POST /api/review-items/{item_id}/action`

待完成内容：

- LLM Ingest / Graph Build 自动生成审核项。
- review_item_actions 历史表。
- merge 动作的目标对象校验和实际合并逻辑。
- 审核项批量处理。
- 更完整的审核统计。

验证：

- 后端测试覆盖创建、筛选、处理动作、跨项目引用校验、非法 action。
- 前端构建通过。

当前状态：部分完成，人工审核队列第一版可用。

### `4-1.deep_research`

已完成内容：

- `ResearchTask` 数据模型：`research_tasks`。
- Research Task 创建、列表、详情 API。
- Research Task 运行 API。
- `deep_research` 任务类型接入统一 Task / Worker runner。
- Search provider 抽象，支持 query 中直接提供 URL，预留 JSON 搜索 API 配置。
- Web fetcher 首版，使用标准库抓取 HTML。
- Content extractor 首版，使用 BeautifulSoup 清洗标题、正文、canonical、author、published_at。
- 抓取网页保存为 external HTML source。
- external source 复用现有 ParseService 解析为 ParsedDocument。
- 单条网页抓取失败不会中断整个 research task。
- 全部候选失败时 research task / worker task 保存失败原因。
- 研究完成后自动生成 `knowledge_gap` review item，关联外部 source。
- 前端 Deep Research 面板。
- 前端研究任务创建、运行、状态和抓取结果摘要。
- 前端运行后刷新任务、资料、审核队列和项目统计。
- `.env.example` 增加 Deep Research 搜索 API 和抓取超时配置示例。

已实现 API：

- `POST /api/projects/{project_id}/research-tasks`
- `GET /api/projects/{project_id}/research-tasks`
- `GET /api/research-tasks/{research_task_id}`
- `POST /api/research-tasks/{research_task_id}/run`

待完成内容：

- Tavily / SerpApi / SearXNG 等正式搜索 provider 适配。
- Playwright 动态网页抓取。
- Robots / rate limit / allowlist 安全策略。
- 外部资料自动进入 LLM ingest 并生成补充 Wiki 页面。
- 自动发现知识空白、冲突观点和薄弱页面。
- 研究结果批量审核和更细粒度进度。

验证：

- 后端测试覆盖研究任务创建、外部 source 创建、网页解析、审核项生成、抓取失败记录、运行 API 创建 worker task。
- 前端构建通过。

当前状态：部分完成，Deep Research 首版可用。

## 未开始

### `4-2.mcp_server`

尚未实现 MCP Server 和工具接口。

### `4-3.auth_permissions_audit`

尚未实现用户登录、项目成员、角色权限。当前只有 operation_logs 基础表和部分业务日志。

### `4-4.enterprise_deploy`

尚未完成企业部署能力。当前仅有基础 Docker Compose / Dockerfile 草稿。

### `5-1.quality_reliability`

尚未实现 LLM 重试、Prompt 版本、Parser fallback、caption cache 等增强。

### `5-2.search_performance`

尚未实现 rerank、图谱扩展检索、批处理、虚拟列表和大图优化。

### `5-3.backup_restore_monitoring`

尚未实现项目导入导出、备份恢复、监控指标。

## 当前已可用端到端链路

当前系统已经可以完成：

```text
创建项目
  ↓
上传资料
  ↓
提交解析任务并查看任务进度
  ↓
查看解析结果
  ↓
提交 source Wiki 生成任务并查看任务进度
  ↓
查看 / 编辑 / 删除 Wiki 页面
  ↓
自动建立 Wiki embedding 索引
  ↓
关键词 / 向量 / 混合搜索 Wiki
  ↓
基于检索结果进行问答并查看引用
  ↓
重建 / 查看知识图谱关系
  ↓
创建 / 筛选 / 处理审核项
  ↓
围绕 URL / Query 创建 Deep Research 任务
  ↓
抓取外部网页并生成 external source / review item
```

## 最近验证记录

最近一次验证：

- 后端：`backend/.venv/bin/python -m pytest backend/tests -q`
- 结果：`26 passed, 3 warnings`
- 前端：`npm run build`
- 结果：通过

## 2026-06-12 PDF 解析远程化

已完成：

- 移除后端本地 PDF 文本层解析和 Docling CLI OCR fallback 代码路径。
- PDF 解析器改为调用远程 HTTP 接口，后端以 `multipart/form-data` 的 `file` 字段上传 PDF。
- 新增配置：
  - `PDF_PARSER_API_URL`
  - `PDF_PARSER_API_KEY`
  - `PDF_PARSER_TIMEOUT_SECONDS`
- 远程接口响应兼容 `markdown` / `markdown_content`、`text` / `text_content`、`pages`、`metadata`、`parser` 等字段。
- 移除后端运行依赖中的 `pymupdf` 和 `docling` 可选依赖入口。
- Dockerfile 不再安装 Tesseract / Docling OCR 依赖。
- 功能测试手册已改为远程 PDF 解析接口测试说明。

最近验证：

- 后端：`backend/.venv/bin/python -m pytest backend/tests/test_parsing.py -q`
- 结果：`4 passed, 1 warning`
