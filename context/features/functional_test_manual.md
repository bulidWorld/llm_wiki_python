# LLM Wiki 功能测试手册

更新时间：2026-06-12

## 1. 测试范围

本手册覆盖当前已实现或部分可用的功能：

- 系统健康检查和基础页面。
- 项目创建、查看、编辑。
- 资料上传、列表、删除、重复识别。
- 资料解析和解析结果预览。
- 异步任务提交、状态刷新、取消。
- Source Wiki 页面生成。
- Wiki 页面新建、编辑、保存、删除。
- Embedding 索引联动和手动重建。
- 关键词 / 向量 / 混合搜索。
- 检索式问答和引用展示。
- 知识图谱构建、查看、节点邻居查看。
- 审核项创建、筛选、处理。
- Deep Research 首版：URL / Query 研究任务、外部网页 source、review item。

不覆盖尚未实现的能力：

- 正式 Celery + Redis 队列。
- LiteLLM 正式摄入生成 concept / entity / synthesis。
- 生产级 pgvector ANN 索引。
- 正式外部搜索 provider、Playwright 动态抓取。
- 登录、权限、MCP、备份恢复、企业部署。

## 2. 测试环境

推荐本地开发模式：

```bash
cd backend
.venv/bin/python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

```bash
cd frontend
npm run dev
```

访问地址：

- 前端：`http://localhost:3000`
- 后端健康检查：`http://localhost:8000/api/health`
- API 文档：`http://localhost:8000/docs`

远程机器访问时，将 `localhost` 替换为服务器 IP。

## 3. 推荐测试数据

准备以下文件：

### Markdown 文件

文件名：`vector-search.md`

```markdown
# 向量搜索

向量搜索通过 embedding 表示文本语义。

## 应用场景

- 知识库问答
- 语义检索
- 推荐系统
```

### TXT 文件

文件名：`notes.txt`

```text
LLM Wiki 支持资料解析、Wiki 编辑、搜索、问答和知识图谱。
```

### HTML 文件

文件名：`external.html`

```html
<!doctype html>
<html>
  <head><title>External Knowledge</title></head>
  <body><main><p>External pages can be parsed into source documents.</p></main></body>
</html>
```

也可以准备 DOCX、XLSX、PDF 用于扩展解析测试。PDF 解析依赖远程 HTTP 解析接口，需要先在后端配置 `PDF_PARSER_API_URL`。

PDF 解析接口配置示例：

```text
PDF_PARSER_API_URL=http://parser.example.com/parse
PDF_PARSER_API_KEY=
PDF_PARSER_TIMEOUT_SECONDS=600
```

## 4. 冒烟测试

### 4.1 后端健康检查

步骤：

1. 打开 `http://localhost:8000/api/health`。
2. 或执行：

```bash
curl http://localhost:8000/api/health
```

预期结果：

- 返回 `status=ok`。
- 返回版本号，例如 `0.1.0`。

### 4.2 前端首页

步骤：

1. 打开 `http://localhost:3000`。
2. 查看页面顶部 API 状态。

预期结果：

- 页面正常加载。
- 顶部显示 API 已连接。
- 左侧显示项目列表；如果没有项目，工作区显示空状态。

## 5. 项目管理

### 5.1 创建项目

步骤：

1. 点击左侧项目区域的新增按钮。
2. 输入：
   - 名称：`功能测试项目`
   - 描述：`用于手工功能测试`
   - 用途：`验证资料、Wiki、搜索、问答和图谱`
   - 页面 Schema：保留默认值或填写 `页面类型包括 source、concept、entity、synthesis`
3. 点击创建。

预期结果：

- 项目创建成功。
- 左侧项目列表出现新项目。
- 右侧工作区显示项目名称、描述和统计卡片。

### 5.2 编辑项目

步骤：

1. 点击项目详情区域的编辑按钮。
2. 修改描述为 `用于完整链路测试`。
3. 保存。

预期结果：

- 弹窗关闭。
- 项目详情描述更新。

## 6. 资料管理

### 6.1 上传资料

步骤：

1. 找到资料面板。
2. 点击上传。
3. 选择 `vector-search.md`。

预期结果：

- 资料列表出现该文件。
- 文件类型显示为 `md`。
- 状态为 `uploaded`。
- 项目统计中的资料数量增加。

### 6.2 重复文件识别

步骤：

1. 再次上传同一个 `vector-search.md`。

预期结果：

- 上传成功。
- 页面提示检测到重复 source id。
- 资料列表出现新增记录或重复提示，后端响应包含 `duplicate_source_id`。

### 6.3 删除资料

步骤：

1. 找到一个测试资料。
2. 点击删除。
3. 在确认弹窗中确认。

预期结果：

- 资料从列表消失。
- 项目统计中的资料数量更新。

## 7. 资料解析和任务状态

### 7.1 提交解析任务

步骤：

1. 上传 `vector-search.md`。
2. 点击该资料行的解析按钮。
3. 观察最近任务面板和资料行任务状态。

预期结果：

- 最近任务出现 `解析资料`。
- 任务状态从等待 / 运行中变为成功。
- 进度最终为 `100%`。
- 资料状态变为 `parsed`。

### 7.2 查看解析结果

步骤：

1. 点击资料行的预览 / 查看解析结果按钮。

预期结果：

- 能看到 Markdown 内容。
- 内容包含 `向量搜索` 和 `embedding`。

### 7.3 解析失败场景

步骤：

1. 手动上传一个内容异常或扩展名支持但内容损坏的文件，例如损坏 PDF。
2. 点击解析。

预期结果：

- 任务状态变为 `failed`。
- 资料状态变为 `failed`。
- 页面展示错误原因。

### 7.4 PDF 远程解析接口

前置条件：

- 后端已配置远程 PDF 解析接口：

```text
PDF_PARSER_API_URL=http://parser.example.com/parse
PDF_PARSER_API_KEY=
PDF_PARSER_TIMEOUT_SECONDS=600
```

- 远程接口支持 `multipart/form-data`，文件字段名为 `file`。
- 推荐远程接口返回 JSON 字段：`title`、`markdown` 或 `markdown_content`、`text` 或 `text_content`、`pages`、`metadata`、`parser`。

步骤：

1. 上传一个 PDF。可使用文本层 PDF，也可使用扫描件 / 图片版 PDF。
2. 点击解析。
3. 等待解析任务完成。

预期结果：

- 资料 parser 显示为远程接口返回的 `parser`，如果接口未返回则显示 `remote-pdf`。
- Markdown 内容包含远程接口解析出的文本。
- 解析结果 metadata 中包含 `remote_pdf_parser_url`。

失败预期：

- 如果没有配置 `PDF_PARSER_API_URL`，解析任务失败。
- 错误提示包含 `PDF 解析接口未配置`。
- 如果远程接口返回 4xx/5xx 或非 JSON，解析任务失败，错误来源为 `PDF_PARSER_REMOTE_ERROR` 或 `PDF_PARSER_INVALID_RESPONSE`。

## 8. Wiki 页面

### 8.1 从资料生成 source Wiki

前置条件：

- 资料已经解析成功。

步骤：

1. 在资料行点击生成 Wiki。
2. 查看最近任务。
3. 等待任务成功。

预期结果：

- 最近任务出现 `生成 Wiki`。
- 成功后 Wiki 面板出现新页面。
- 页面类型为 `source`。
- 内容包含来源文件名、Source ID、摘要和解析内容。
- 资料状态更新为 `done`。

### 8.2 新建 Wiki 页面

步骤：

1. 在 Wiki 面板点击新建。
2. 输入：
   - 标题：`语义检索`
   - 路径：`wiki/concepts/semantic-search.md`
   - 类型：`concept`
   - 内容：

```markdown
# 语义检索

语义检索通过 embedding 衡量查询和文档的相似度。

相关页面：[[wiki/sources/vector-search|向量搜索资料]]
```

3. 保存。

预期结果：

- 页面保存成功。
- Wiki 列表出现新页面。
- 项目统计中的 Wiki 数量增加。

### 8.3 编辑 Wiki 页面

步骤：

1. 打开 `语义检索` 页面。
2. 追加一段：

```markdown
## 测试备注

这是一次手工编辑验证。
```

3. 保存。

预期结果：

- 保存成功。
- 刷新页面后内容仍存在。
- 搜索索引和图谱会在保存后自动更新。

### 8.4 删除 Wiki 页面

步骤：

1. 新建一个临时页面。
2. 点击删除。
3. 确认删除。

预期结果：

- 页面从 Wiki 列表消失。
- 项目统计中的 Wiki 数量更新。

## 9. Embedding 索引

### 9.1 页面自动索引

步骤：

1. 新建或更新 Wiki 页面。
2. 打开 API 文档或用 curl 查询页面 embedding：

```bash
curl http://localhost:8000/api/wiki/pages/<page_id>/embeddings
```

预期结果：

- 返回 embedding chunk 列表。
- chunk metadata 包含 `page_id`、`path`、`title`、`page_type`。

### 9.2 手动重建项目索引

步骤：

1. 在搜索面板点击重建项目索引。
2. 查看最近任务。

预期结果：

- 出现 `重建项目索引` 任务。
- 任务成功后进度为 `100%`。

## 10. 搜索

### 10.1 关键词搜索

步骤：

1. 在搜索面板选择关键词模式。
2. 输入 `语义检索`。
3. 点击搜索。

预期结果：

- 返回相关 Wiki 页面。
- 结果包含标题、路径、摘要和分数。
- 点击结果可以定位到对应 Wiki 页面。

### 10.2 向量搜索

步骤：

1. 选择向量模式。
2. 输入 `embedding 相似度`。
3. 搜索。

预期结果：

- 返回语义相关页面。
- 即使关键词不完全一致，也能命中相关内容。

### 10.3 混合搜索

步骤：

1. 选择混合模式。
2. 输入 `知识库问答`。
3. 搜索。

预期结果：

- 结果来自关键词和向量检索合并。
- 没有明显重复结果。

### 10.4 空 query 校验

步骤：

1. 清空搜索框。
2. 发起搜索。

预期结果：

- 前端或后端拒绝请求。
- 页面显示请求参数不合法或相近提示。

## 11. 问答

### 11.1 创建会话并提问

步骤：

1. 找到问答面板。
2. 新建或选择会话。
3. 输入：`什么是语义检索？`
4. 发送。

预期结果：

- 用户消息显示在消息列表。
- 助手返回基于检索上下文的回答。
- 回答下方展示引用。

### 11.2 引用检查

步骤：

1. 查看助手回答的引用列表。

预期结果：

- 引用包含 Wiki 页面标题、路径、分数、页面类型。
- 引用与问题相关。

## 12. 知识图谱

### 12.1 图谱摘要

步骤：

1. 确保项目中至少有两个 Wiki 页面。
2. 一个页面内容中包含另一个页面的 wikilink，例如 `[[wiki/concepts/semantic-search.md|语义检索]]`。
3. 打开图谱面板。

预期结果：

- 显示节点数、边数、社区数量。
- SVG 画布显示节点和边。

### 12.2 节点搜索和过滤

步骤：

1. 在图谱节点搜索框输入 `语义`。
2. 调整节点类型过滤或最小边权重。

预期结果：

- 节点列表 / 画布随筛选变化。
- 无匹配时展示空状态。

### 12.3 查看邻居

步骤：

1. 点击图谱中的一个 Wiki 节点。

预期结果：

- 右侧展示节点详情。
- 显示邻居节点。
- 点击 Wiki 节点可定位到 Wiki 面板对应页面。

## 13. 审核队列

### 13.1 手动创建审核项

步骤：

1. 打开审核队列面板。
2. 点击新建审核项。

预期结果：

- 新增一条 `knowledge_gap` 类型审核项。
- 默认状态为 `open`。

### 13.2 筛选审核项

步骤：

1. 设置类型、严重程度、状态筛选。

预期结果：

- 列表只显示符合条件的审核项。

### 13.3 处理审核项

步骤：

1. 选择一条审核项。
2. 输入处理备注。
3. 点击接受、拒绝、修复或忽略。

预期结果：

- 审核项状态更新为对应状态。
- 处理备注写入 `suggestion.last_action.comment`。

## 14. Deep Research

### 14.1 使用直接 URL 创建研究任务

前置条件：

- 后端可以访问目标 URL。
- 当前首版尚未做完整 SSRF / allowlist 防护，测试时请使用可信公开网页或本地测试 HTML 服务。

步骤：

1. 打开 Deep Research 面板。
2. 输入：
   - 主题：`外部网页资料测试`
   - Query / URL：`https://example.com`
3. 点击创建。

预期结果：

- 研究任务创建成功。
- 列表出现该研究任务，状态为 `pending`。

### 14.2 运行研究任务

步骤：

1. 点击研究任务行的运行按钮。
2. 查看最近任务面板中的 `Deep Research` 任务。

预期结果：

- 最近任务出现 `Deep Research`。
- 任务从等待 / 运行中变为成功或失败。
- 成功时研究任务状态为 `success`。
- 抓取成功数量大于 0。
- 资料面板新增 external HTML source。
- 审核队列新增 `knowledge_gap` 审核项，suggestion.origin 为 `deep_research`。

### 14.3 无搜索配置场景

步骤：

1. 创建研究任务，Query 填纯文本，例如 `semantic search papers`。
2. 不配置 `RESEARCH_SEARCH_API_URL`。
3. 运行研究任务。

预期结果：

- 任务失败。
- 错误提示说明没有可用搜索结果，可在 query 中直接提供 URL 或配置搜索 API。

### 14.4 抓取失败场景

步骤：

1. 创建研究任务，Query 填不可访问 URL，例如 `https://127.0.0.1:1/not-found`。
2. 运行研究任务。

预期结果：

- 若所有候选 URL 都失败，研究任务状态为 `failed`。
- result.failed 中保存失败 URL 和错误原因。
- worker task 保存 error_message。

## 15. 任务取消

步骤：

1. 提交一个解析或 Deep Research 任务。
2. 在最近任务面板点击取消。

预期结果：

- 任务状态变为 `cancelled`。
- 运行中任务统计减少。

注意：

- 当前为软取消。
- 很短的任务可能在点击取消前已经完成。

## 16. API 抽查清单

可用 curl 或 API Docs 抽查以下接口。

### 系统

```text
GET /api/health
GET /api/version
```

### 项目

```text
POST /api/projects
GET /api/projects
GET /api/projects/{project_id}
PUT /api/projects/{project_id}
```

### 资料

```text
POST /api/projects/{project_id}/sources/upload
GET /api/projects/{project_id}/sources
GET /api/sources/{source_id}
DELETE /api/sources/{source_id}
POST /api/sources/{source_id}/parse-task
GET /api/sources/{source_id}/parsed-document
```

### Wiki

```text
GET /api/projects/{project_id}/wiki/pages
POST /api/projects/{project_id}/wiki/pages
GET /api/wiki/pages/{page_id}
PUT /api/wiki/pages/{page_id}
DELETE /api/wiki/pages/{page_id}
POST /api/sources/{source_id}/generate-source-page-task
```

### 索引和搜索

```text
GET /api/wiki/pages/{page_id}/embeddings
POST /api/wiki/pages/{page_id}/embeddings/rebuild
POST /api/wiki/pages/{page_id}/embeddings/rebuild-task
POST /api/projects/{project_id}/embeddings/rebuild
POST /api/projects/{project_id}/embeddings/rebuild-task
POST /api/projects/{project_id}/search
```

### 问答

```text
POST /api/projects/{project_id}/conversations
GET /api/projects/{project_id}/conversations
GET /api/conversations/{conversation_id}
POST /api/conversations/{conversation_id}/messages
POST /api/conversations/{conversation_id}/messages/stream
```

### 图谱

```text
GET /api/projects/{project_id}/graph
POST /api/projects/{project_id}/graph/rebuild
GET /api/graph/nodes/{node_id}/neighbors
```

### 审核

```text
POST /api/projects/{project_id}/review-items
GET /api/projects/{project_id}/review-items
GET /api/review-items/{item_id}
POST /api/review-items/{item_id}/action
```

### Deep Research

```text
POST /api/projects/{project_id}/research-tasks
GET /api/projects/{project_id}/research-tasks
GET /api/research-tasks/{research_task_id}
POST /api/research-tasks/{research_task_id}/run
```

## 17. 回归测试命令

后端全量测试：

```bash
cd backend
.venv/bin/python -m pytest tests -q
```

前端构建：

```bash
cd frontend
npm run build
```

预期结果：

- 后端测试全部通过。
- 前端构建成功。

## 18. 常见问题

### 前端显示 API 未连接

检查：

1. 后端是否运行在 `8000`。
2. 浏览器是否能访问 `http://localhost:8000/api/health`。
3. 如果远程访问，确认前端调用的是服务器 IP 的 `8000` 端口。

### 任务一直 running

可能原因：

- 当前本地 runner 依赖 FastAPI BackgroundTasks。
- API 进程重启或异常可能导致任务状态没有最终更新。
- 正式 Celery + Redis Worker 尚未接入。

处理：

1. 查看后端日志。
2. 查询任务详情接口。
3. 必要时重新提交任务。

### Deep Research 纯文本 query 失败

原因：

- 当前未配置正式搜索 provider。

处理：

1. Query 中直接提供 URL。
2. 或配置 `RESEARCH_SEARCH_API_URL`。

### Deep Research 抓取失败

可能原因：

- 目标网页不可访问。
- 网站拒绝非浏览器请求。
- 内容过大或不是 HTML。
- 当前尚未接入 Playwright 动态抓取。

### 图谱为空

可能原因：

- 项目中没有 Wiki 页面。
- 页面之间没有 wikilink 或共享 source。

处理：

1. 新建至少两个 Wiki 页面。
2. 在内容中添加 `[[path|alias]]` 格式链接。
3. 更新页面后重新查看图谱。
