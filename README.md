# LLM Wiki Python

Python + Web 版 LLM Wiki 知识库平台。

## 当前进度

已完成首个开发切片：

- FastAPI 后端骨架。
- React / Next.js 前端骨架。
- 健康检查和版本接口。
- 项目创建、列表、详情、编辑。
- 资料上传、列表、详情、删除、重复 sha256 识别。
- Markdown / TXT / HTML / DOCX / XLSX / PDF / 图片基础解析。
- ParsedDocument 查看接口。
- Wiki 页面列表、创建、编辑、删除。
- 从已解析资料生成 source Wiki 页面。
- Wiki 页面 chunk 切分和 embedding 索引。
- 关键词 / 向量 / 混合搜索。
- 基于知识库检索的问答会话、消息保存和引用溯源。
- 基于 Wiki 链接、来源重叠和类型亲和的知识图谱构建。
- 图谱画布、节点搜索、类型过滤、权重过滤和邻居高亮。
- 审核项队列、筛选和处理动作。
- 统一配置、日志、异常响应。
- 本地存储目录和 Docker Compose 基础服务。

## 本地后端

推荐使用 `uv`：

```bash
cd backend
uv run --extra dev uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

也可以使用 venv + pip：

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

默认使用 SQLite：`backend/llm_wiki.db`。

## 本地前端

```bash
cd frontend
npm install
npm run dev
```

访问：

```text
http://0.0.0.0:3000
```

如果从其他机器访问，请使用服务所在机器的 IP：

```text
http://<server-ip>:3000
```

前端默认会自动调用：

```text
http://<server-ip>:8000/api
```

## Docker Compose

```bash
cp .env.example .env
docker compose up --build
```

服务：

```text
Frontend: http://localhost:3000
Backend:  http://localhost:8000
API Docs: http://localhost:8000/docs
```

## API

```text
GET  /api/health
GET  /api/version
POST /api/projects
GET  /api/projects
GET  /api/projects/{project_id}
PUT  /api/projects/{project_id}
POST /api/projects/{project_id}/sources/upload
GET  /api/projects/{project_id}/sources
POST /api/sources/{source_id}/parse
GET  /api/sources/{source_id}/parsed-document
POST /api/sources/{source_id}/generate-source-page
GET  /api/projects/{project_id}/wiki/pages
POST /api/projects/{project_id}/wiki/pages
PUT  /api/wiki/pages/{page_id}
DELETE /api/wiki/pages/{page_id}
GET  /api/wiki/pages/{page_id}/embeddings
POST /api/wiki/pages/{page_id}/embeddings/rebuild
POST /api/wiki/pages/{page_id}/embeddings/rebuild-task
POST /api/projects/{project_id}/embeddings/rebuild
POST /api/projects/{project_id}/embeddings/rebuild-task
POST /api/projects/{project_id}/search
POST /api/projects/{project_id}/conversations
GET  /api/projects/{project_id}/conversations
GET  /api/conversations/{conversation_id}
POST /api/conversations/{conversation_id}/messages
POST /api/conversations/{conversation_id}/messages/stream
GET  /api/projects/{project_id}/graph
POST /api/projects/{project_id}/graph/rebuild
GET  /api/graph/nodes/{node_id}/neighbors
POST /api/projects/{project_id}/review-items
GET  /api/projects/{project_id}/review-items
GET  /api/review-items/{item_id}
POST /api/review-items/{item_id}/action
```

## 验证

```bash
cd backend
uv run --extra dev pytest

cd ../frontend
npm run build
```
