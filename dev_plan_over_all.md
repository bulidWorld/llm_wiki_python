# Python + Web 版 LLM Wiki 系统设计文档

## 1. 项目目标

本项目目标是将原本基于 **Tauri + Rust + React** 的本地桌面知识库系统，改造为基于 **Python 后端 + Web 前端** 的知识库平台。

系统核心能力包括：

1. 导入 PDF、Word、Excel、Markdown、网页等资料；
2. 对原始资料进行解析、清洗、图片提取、表格提取；
3. 通过 LLM 两步摄入流程生成结构化 Wiki；
4. 支持 Markdown Wiki 页面编辑、预览、溯源；
5. 支持关键词搜索、向量搜索、图谱扩展搜索；
6. 支持基于知识库的聊天问答；
7. 支持知识图谱、社区发现、知识空白检测；
8. 支持人工审核 LLM 生成内容；
9. 支持 MCP / API 给其他 AI Agent 调用；
10. 后续支持多人协作、权限、审计、企业部署。

---

# 阶段 0：基础架构阶段

## 0.1 阶段目标

搭建系统的基础工程骨架，完成前后端、数据库、任务队列、文件存储、配置管理、日志系统等基础设施。

本阶段不追求完整业务功能，重点是让项目具备可持续开发能力。

## 0.2 技术选型

### 前端

| 技术                | 用途          |
| ----------------- | ----------- |
| React / Next.js   | Web 前端框架    |
| TypeScript        | 类型约束        |
| Tailwind CSS      | 样式系统        |
| shadcn/ui         | UI 组件       |
| TanStack Query    | API 请求和缓存   |
| Zustand           | 前端状态管理      |
| react-markdown    | Markdown 渲染 |
| Milkdown / TipTap | 后续 Wiki 编辑器 |

如果偏纯前后端分离，可以用：

```text
Vite + React + TypeScript
```

如果后续要做企业平台、路由、登录页、管理后台，建议用：

```text
Next.js + React + TypeScript
```

### 后端

| 技术                    | 用途        |
| --------------------- | --------- |
| FastAPI               | 后端 API 服务 |
| Uvicorn               | ASGI 运行服务 |
| Pydantic              | 数据校验      |
| SQLAlchemy / SQLModel | ORM       |
| Alembic               | 数据库迁移     |
| PostgreSQL            | 主数据库      |
| Redis                 | 缓存、任务队列   |
| Celery / RQ           | 异步任务      |
| MinIO / 本地文件系统        | 原始文件存储    |
| Loguru / structlog    | 日志        |
| LiteLLM               | 多模型统一调用   |

### 开发部署

| 技术                         | 用途          |
| -------------------------- | ----------- |
| Docker Compose             | 本地开发环境      |
| Poetry / uv                | Python 依赖管理 |
| pnpm / npm                 | 前端依赖管理      |
| Nginx                      | 后续反向代理      |
| GitHub Actions / GitLab CI | 后续 CI/CD    |

---

## 0.3 系统总体架构

```text
┌──────────────────────────────────────┐
│              Web Frontend             │
│ React / Next.js / Tailwind / shadcn   │
└──────────────────┬───────────────────┘
                   │ HTTP / SSE / WS
┌──────────────────▼───────────────────┐
│              FastAPI Backend          │
│ 项目 / 文档 / Wiki / 搜索 / Chat / 图谱 │
└───────┬──────────┬──────────┬────────┘
        │          │          │
        │          │          │
┌───────▼───┐ ┌────▼─────┐ ┌──▼─────────┐
│PostgreSQL │ │ Redis    │ │ File Store │
│业务数据    │ │任务/缓存 │ │原始文件/资产│
└───────┬───┘ └────┬─────┘ └──┬─────────┘
        │          │          │
┌───────▼──────────▼──────────▼────────┐
│              Worker Layer             │
│ 文档解析 / LLM 摄入 / 向量化 / 图谱计算 │
└──────────────────────────────────────┘
```

---

## 0.4 目录结构

```text
llm-wiki-python/
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   ├── components/
│   │   ├── features/
│   │   ├── lib/
│   │   ├── stores/
│   │   └── types/
│   ├── package.json
│   └── tsconfig.json
│
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── api/
│   │   ├── core/
│   │   ├── db/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   ├── workers/
│   │   └── utils/
│   ├── alembic/
│   ├── pyproject.toml
│   └── Dockerfile
│
├── storage/
│   ├── raw/
│   ├── parsed/
│   ├── wiki/
│   ├── assets/
│   └── vector/
│
├── docker-compose.yml
└── README.md
```

---

## 0.5 后端基础模块

### 0.5.1 配置模块

文件：

```text
backend/app/core/config.py
```

配置内容：

```text
数据库地址
Redis 地址
文件存储路径
LLM API Key
Embedding API Key
最大上传文件大小
允许的文件类型
任务并发数
日志级别
```

建议使用：

```python
pydantic-settings
```

---

### 0.5.2 数据库模块

文件：

```text
backend/app/db/session.py
backend/app/db/base.py
backend/app/models/
```

基础表：

```text
users
projects
settings
operation_logs
```

---

### 0.5.3 API 路由模块

基础路由：

```text
GET /api/health
GET /api/version
GET /api/settings
PUT /api/settings
```

---

## 0.6 数据库基础表

### projects

```sql
CREATE TABLE projects (
    id UUID PRIMARY KEY,
    name VARCHAR(200) NOT NULL,
    description TEXT,
    purpose TEXT,
    schema_text TEXT,
    root_path TEXT,
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL
);
```

### operation_logs

```sql
CREATE TABLE operation_logs (
    id UUID PRIMARY KEY,
    project_id UUID,
    user_id UUID,
    action VARCHAR(100) NOT NULL,
    target_type VARCHAR(100),
    target_id UUID,
    detail JSONB,
    created_at TIMESTAMP NOT NULL
);
```

---

## 0.7 阶段接口

### 健康检查

```http
GET /api/health
```

返回：

```json
{
  "status": "ok",
  "version": "0.1.0"
}
```

### 创建项目

```http
POST /api/projects
```

请求：

```json
{
  "name": "企业知识库",
  "description": "公司内部项目文档、运维记录和方案沉淀",
  "purpose": "用于沉淀项目知识，辅助检索、问答和知识图谱分析",
  "schema_text": "页面类型包括 source、concept、entity、synthesis"
}
```

### 获取项目列表

```http
GET /api/projects
```

---

## 0.8 阶段验收标准

1. 前端可以访问后端健康检查接口；
2. 可以创建、查看、编辑项目；
3. PostgreSQL、Redis、后端、前端可以通过 Docker Compose 启动；
4. 后端有统一日志；
5. 后端有统一异常返回格式；
6. 已经具备后续模块扩展目录结构。

---

# 阶段 1：资料导入与 Wiki 生成阶段

## 1.1 阶段目标

实现从原始资料到结构化 Wiki 页面的完整链路。

核心流程：

```text
上传资料
  ↓
保存原始文件
  ↓
解析文本 / 表格 / 图片
  ↓
LLM 第一步分析
  ↓
LLM 第二步生成 Wiki
  ↓
保存 Markdown 页面
  ↓
生成页面元数据
```

本阶段完成后，系统应该可以把一个 PDF、Word 或 Markdown 文件自动转换成 Wiki 页面。

---

## 1.2 功能范围

### 包含

1. 文件上传；
2. 原始文件管理；
3. 文档解析；
4. 图片提取；
5. 表格提取；
6. 两步 LLM 摄入；
7. Wiki 页面生成；
8. Wiki 页面查看；
9. Wiki 页面编辑；
10. 简单来源溯源。

### 暂不包含

1. 向量搜索；
2. 图谱社区检测；
3. 多用户权限；
4. MCP；
5. 企业审批流。

---

## 1.3 模块拆分

```text
Source Management
文档解析 Parser
资产提取 Asset Extractor
LLM Ingest
Wiki Page
Review 初版
Task Worker
```

---

## 1.4 Source 原始资料模块

### 1.4.1 作用

管理用户上传或导入的原始资料。

支持文件类型：

```text
.pdf
.docx
.xlsx
.md
.txt
.html
.png
.jpg
.jpeg
```

后续可扩展：

```text
.pptx
.csv
.epub
网页 URL
```

---

### 1.4.2 数据表 sources

```sql
CREATE TABLE sources (
    id UUID PRIMARY KEY,
    project_id UUID NOT NULL REFERENCES projects(id),
    filename VARCHAR(500) NOT NULL,
    original_filename VARCHAR(500) NOT NULL,
    file_type VARCHAR(50) NOT NULL,
    mime_type VARCHAR(100),
    storage_path TEXT NOT NULL,
    sha256 VARCHAR(128) NOT NULL,
    size_bytes BIGINT NOT NULL,
    status VARCHAR(50) NOT NULL,
    parser VARCHAR(100),
    error_message TEXT,
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL
);
```

status 可选值：

```text
uploaded
parsing
parsed
ingesting
done
failed
deleted
```

---

### 1.4.3 接口

#### 上传文件

```http
POST /api/projects/{project_id}/sources/upload
Content-Type: multipart/form-data
```

返回：

```json
{
  "source_id": "uuid",
  "filename": "example.pdf",
  "status": "uploaded"
}
```

#### 获取资料列表

```http
GET /api/projects/{project_id}/sources
```

#### 获取资料详情

```http
GET /api/sources/{source_id}
```

#### 删除资料

```http
DELETE /api/sources/{source_id}
```

---

## 1.5 文档解析模块

### 1.5.1 设计原则

不同文件格式使用不同 Parser，但统一输出为 `ParsedDocument`。

```python
class ParsedDocument(BaseModel):
    title: str | None
    text: str
    markdown: str
    pages: list[ParsedPage]
    tables: list[ParsedTable]
    images: list[ParsedImage]
    metadata: dict
```

---

### 1.5.2 Parser 列表

| 文件类型     | Parser                      |
| -------- | --------------------------- |
| PDF 普通解析 | PyMuPDF                     |
| PDF 复杂解析 | Docling / MinerU 可选         |
| Word     | python-docx / Docling       |
| Excel    | pandas + openpyxl           |
| Markdown | 直接读取                        |
| HTML     | trafilatura / BeautifulSoup |
| 图片       | OCR + 视觉模型描述                |

---

### 1.5.3 解析任务流程

```text
source uploaded
  ↓
创建 parse task
  ↓
Worker 获取文件
  ↓
根据 file_type 选择 parser
  ↓
输出 ParsedDocument
  ↓
保存 parsed_documents
  ↓
更新 source.status = parsed
```

---

### 1.5.4 数据表 parsed_documents

```sql
CREATE TABLE parsed_documents (
    id UUID PRIMARY KEY,
    project_id UUID NOT NULL REFERENCES projects(id),
    source_id UUID NOT NULL REFERENCES sources(id),
    title TEXT,
    text_content TEXT,
    markdown_content TEXT,
    metadata JSONB,
    parser VARCHAR(100),
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL
);
```

---

## 1.6 图片资产模块

### 1.6.1 作用

从 PDF、Word、网页中提取图片，并生成图片描述，方便后续搜索和问答。

### 1.6.2 流程

```text
解析文档
  ↓
发现图片
  ↓
保存到 storage/assets/
  ↓
计算 sha256
  ↓
查缓存
  ↓
无缓存则调用视觉模型
  ↓
保存 caption
```

---

### 1.6.3 数据表 image_assets

```sql
CREATE TABLE image_assets (
    id UUID PRIMARY KEY,
    project_id UUID NOT NULL REFERENCES projects(id),
    source_id UUID REFERENCES sources(id),
    file_path TEXT NOT NULL,
    page_no INTEGER,
    sha256 VARCHAR(128) NOT NULL,
    width INTEGER,
    height INTEGER,
    caption TEXT,
    caption_model VARCHAR(100),
    metadata JSONB,
    created_at TIMESTAMP NOT NULL
);
```

---

## 1.7 LLM 两步摄入模块

### 1.7.1 设计目标

不要让 LLM 一次性“读文档生成页面”，而是分两步：

```text
第一步：分析资料
第二步：生成 Wiki 页面
```

这样更稳定，也方便后续调试和审核。

---

### 1.7.2 Step 1：Analysis

输入：

```text
项目 purpose
项目 schema
已有 Wiki index
当前 parsed document
图片 caption
表格摘要
```

输出结构：

```json
{
  "source_summary": "资料摘要",
  "key_entities": [],
  "key_concepts": [],
  "main_claims": [],
  "possible_pages": [],
  "related_existing_pages": [],
  "conflicts": [],
  "knowledge_gaps": [],
  "suggested_review_items": []
}
```

---

### 1.7.3 Step 2：Generation

输入：

```text
Step 1 analysis_json
项目 schema
已有页面列表
原始资料引用
```

输出：

```json
{
  "pages": [
    {
      "path": "wiki/sources/example.md",
      "title": "example.pdf 摘要",
      "page_type": "source",
      "frontmatter": {},
      "content_md": ""
    }
  ],
  "links": [],
  "review_items": []
}
```

---

## 1.8 Wiki 页面模块

### 1.8.1 Wiki 页面类型

| 类型         | 说明          |
| ---------- | ----------- |
| source     | 原始资料摘要      |
| concept    | 概念、理论、技术点   |
| entity     | 人物、组织、系统、产品 |
| synthesis  | 多资料综合分析     |
| comparison | 对比页面        |
| note       | 人工补充笔记      |

---

### 1.8.2 数据表 wiki_pages

```sql
CREATE TABLE wiki_pages (
    id UUID PRIMARY KEY,
    project_id UUID NOT NULL REFERENCES projects(id),
    path TEXT NOT NULL,
    title TEXT NOT NULL,
    page_type VARCHAR(50) NOT NULL,
    content_md TEXT NOT NULL,
    frontmatter JSONB,
    source_ids UUID[],
    content_hash VARCHAR(128),
    created_by VARCHAR(50),
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL
);
```

---

### 1.8.3 页面 frontmatter 示例

```markdown
---
type: concept
title: 向量语义搜索
sources:
  - source_id: xxx
confidence: medium
created_by: llm
---

# 向量语义搜索

向量语义搜索是一种基于 embedding 的检索方式。

相关页面：[[RAG]]、[[Embedding]]、[[LanceDB]]
```

---

### 1.8.4 接口

#### 获取 Wiki 页面列表

```http
GET /api/projects/{project_id}/wiki/pages
```

#### 获取页面详情

```http
GET /api/wiki/pages/{page_id}
```

#### 更新页面

```http
PUT /api/wiki/pages/{page_id}
```

请求：

```json
{
  "title": "向量语义搜索",
  "content_md": "# 向量语义搜索\n..."
}
```

#### 删除页面

```http
DELETE /api/wiki/pages/{page_id}
```

---

## 1.9 任务模块

### 1.9.1 数据表 tasks

```sql
CREATE TABLE tasks (
    id UUID PRIMARY KEY,
    project_id UUID REFERENCES projects(id),
    source_id UUID REFERENCES sources(id),
    task_type VARCHAR(100) NOT NULL,
    status VARCHAR(50) NOT NULL,
    progress INTEGER DEFAULT 0,
    message TEXT,
    result JSONB,
    error_message TEXT,
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL
);
```

task_type：

```text
parse_source
ingest_source
generate_wiki
extract_images
```

status：

```text
pending
running
success
failed
cancelled
```

---

## 1.10 阶段页面设计

### 项目首页

显示：

```text
项目名称
资料数量
Wiki 页面数量
最近导入资料
最近生成页面
任务状态
```

### 资料管理页

显示：

```text
文件名
类型
大小
状态
上传时间
解析器
操作：解析 / 摄入 / 删除
```

### Wiki 页面页

布局：

```text
左侧：Wiki 树
中间：Markdown 编辑器
右侧：预览 / 元数据 / 来源
```

---

## 1.11 阶段验收标准

1. 可以创建项目；
2. 可以上传 PDF、DOCX、MD；
3. 可以解析文档内容；
4. 可以调用 LLM 生成 source 页面；
5. 可以生成 concept / entity 页面；
6. 可以查看和编辑 Wiki 页面；
7. 页面保留来源引用；
8. 任务状态可查看；
9. 失败任务有错误信息；
10. 同一个文件重复上传可以通过 sha256 识别。

---

# 阶段 2：搜索与问答阶段

## 2.1 阶段目标

实现知识库的检索和聊天问答能力。

核心能力：

```text
关键词搜索
向量语义搜索
混合检索
上下文组装
聊天问答
引用溯源
```

---

## 2.2 技术选型

| 能力        | 技术                                           |
| --------- | -------------------------------------------- |
| 关键词搜索     | PostgreSQL Full Text Search                  |
| 向量搜索      | pgvector / LanceDB / Qdrant                  |
| Embedding | OpenAI-compatible embedding                  |
| 重排        | bge-reranker / Jina reranker / LLM rerank 可选 |
| 聊天流式输出    | SSE                                          |
| Token 计算  | tiktoken                                     |
| LLM 网关    | LiteLLM                                      |

企业服务端优先建议：

```text
PostgreSQL + pgvector
```

个人本地版优先建议：

```text
LanceDB
```

---

## 2.3 搜索模块设计

### 2.3.1 检索对象

搜索对象包括：

```text
Wiki 页面
原始资料摘要
图片 caption
表格内容
聊天记录，可选
```

第一版重点搜索 Wiki 页面。

---

### 2.3.2 检索流程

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

后续阶段再加入图谱扩展。

---

## 2.4 Embedding 模块

### 2.4.1 切分策略

Wiki 页面需要切成 chunks。

```text
按标题切分
按段落切分
最大 token 控制
保留页面路径和标题
保留 source_ids
```

chunk 示例：

```json
{
  "page_id": "uuid",
  "chunk_index": 1,
  "title": "向量语义搜索",
  "text": "向量语义搜索是一种...",
  "metadata": {
    "path": "wiki/concepts/vector-search.md",
    "page_type": "concept"
  }
}
```

---

### 2.4.2 数据表 embeddings

如果用 pgvector：

```sql
CREATE TABLE embeddings (
    id UUID PRIMARY KEY,
    project_id UUID NOT NULL REFERENCES projects(id),
    page_id UUID REFERENCES wiki_pages(id),
    source_id UUID REFERENCES sources(id),
    chunk_index INTEGER NOT NULL,
    chunk_text TEXT NOT NULL,
    embedding VECTOR(1536),
    metadata JSONB,
    created_at TIMESTAMP NOT NULL
);
```

维度根据实际 embedding 模型调整。

---

### 2.4.3 向量更新时机

在以下场景触发：

```text
新 Wiki 页面生成
Wiki 页面内容修改
Wiki 页面删除
手动重建索引
Embedding 模型切换
```

---

## 2.5 混合搜索接口

### 搜索接口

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

---

## 2.6 Chat 问答模块

### 2.6.1 问答流程

```text
用户提问
  ↓
创建 conversation / message
  ↓
调用 search
  ↓
选择 topN 结果
  ↓
按 token budget 组装上下文
  ↓
调用 LLM
  ↓
流式返回答案
  ↓
保存引用
```

---

### 2.6.2 上下文组装规则

上下文组成：

```text
项目 purpose
相关 Wiki 页面
相关 source 摘要
图片 caption，可选
用户当前问题
历史对话摘要
```

控制策略：

```text
优先 source 页面
优先高分搜索结果
优先人工审核通过页面
控制总 token
重复内容去重
```

---

## 2.7 数据表

### conversations

```sql
CREATE TABLE conversations (
    id UUID PRIMARY KEY,
    project_id UUID NOT NULL REFERENCES projects(id),
    title TEXT,
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL
);
```

### messages

```sql
CREATE TABLE messages (
    id UUID PRIMARY KEY,
    conversation_id UUID NOT NULL REFERENCES conversations(id),
    role VARCHAR(50) NOT NULL,
    content TEXT NOT NULL,
    metadata JSONB,
    created_at TIMESTAMP NOT NULL
);
```

### message_citations

```sql
CREATE TABLE message_citations (
    id UUID PRIMARY KEY,
    message_id UUID NOT NULL REFERENCES messages(id),
    page_id UUID REFERENCES wiki_pages(id),
    source_id UUID REFERENCES sources(id),
    quote TEXT,
    metadata JSONB
);
```

---

## 2.8 Chat 接口

### 创建会话

```http
POST /api/projects/{project_id}/conversations
```

### 获取会话列表

```http
GET /api/projects/{project_id}/conversations
```

### 发送消息

```http
POST /api/conversations/{conversation_id}/messages
```

请求：

```json
{
  "content": "这个项目里的知识图谱怎么实现？"
}
```

### 流式聊天

```http
POST /api/conversations/{conversation_id}/messages/stream
```

返回 SSE：

```text
event: token
data: {"text": "知识"}

event: token
data: {"text": "图谱"}

event: done
data: {"message_id": "uuid"}
```

---

## 2.9 阶段页面设计

### 搜索页

包含：

```text
搜索框
搜索模式选择：关键词 / 向量 / 混合
结果列表
结果类型筛选
点击跳转 Wiki 页面
```

### Chat 页

三栏布局：

```text
左侧：会话列表
中间：聊天窗口
右侧：引用来源 / 检索结果 / 上下文页面
```

---

## 2.10 阶段验收标准

1. Wiki 页面生成后可以创建 embedding；
2. 用户可以关键词搜索 Wiki 页面；
3. 用户可以向量搜索 Wiki 页面；
4. 混合搜索能合并并去重结果；
5. 用户可以基于知识库聊天；
6. LLM 回答带引用；
7. 聊天记录可保存；
8. 流式输出正常；
9. Wiki 页面修改后可以重建索引；
10. 搜索结果能跳转对应页面。

---

# 阶段 3：知识图谱与审核阶段

## 3.1 阶段目标

实现知识关系计算、图谱展示、社区发现、LLM 生成内容审核。

核心能力：

```text
Wiki link 解析
知识图谱构建
四信号边权重
Louvain 社区发现
图谱可视化
Review items 审核
知识空白检测初版
```

---

## 3.2 技术选型

| 能力               | 技术                      |
| ---------------- | ----------------------- |
| 图计算              | NetworkX                |
| Louvain          | python-louvain          |
| 图谱展示             | sigma.js / cytoscape.js |
| Markdown link 解析 | markdown-it-py / 正则     |
| 后端图谱缓存           | PostgreSQL              |
| 前端交互             | React + sigma.js        |

---

## 3.3 知识图谱模型

### 节点类型

```text
wiki_page
source
concept
entity
topic
image
```

第一版可以只做：

```text
wiki_page
source
```

---

### 边类型

```text
direct_link
source_overlap
semantic_related
same_type
generated_relation
```

---

## 3.4 四信号边权重

保留原项目思想：

```text
edge_weight =
  direct_link_score * 3.0
+ source_overlap_score * 4.0
+ adamic_adar_score * 1.5
+ type_affinity_score * 1.0
```

### 信号 1：直接链接

如果页面 A 中出现：

```markdown
[[页面B]]
```

则 A 与 B 建立直接边。

### 信号 2：来源重叠

如果两个页面引用相同 source_id，则建立来源重叠关系。

### 信号 3：Adamic-Adar

如果两个页面共享很多共同邻居，则相关性增强。

### 信号 4：类型亲和

同类页面有轻微加权。例如：

```text
concept - concept
entity - entity
source - source
```

---

## 3.5 数据表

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

---

## 3.6 图谱构建流程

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

---

## 3.7 图谱接口

### 获取项目图谱

```http
GET /api/projects/{project_id}/graph
```

返回：

```json
{
  "nodes": [
    {
      "id": "uuid",
      "label": "向量语义搜索",
      "type": "concept",
      "community": 1
    }
  ],
  "edges": [
    {
      "id": "uuid",
      "source": "node1",
      "target": "node2",
      "weight": 5.2,
      "type": "mixed"
    }
  ]
}
```

### 获取节点邻居

```http
GET /api/graph/nodes/{node_id}/neighbors
```

### 重建图谱

```http
POST /api/projects/{project_id}/graph/rebuild
```

---

## 3.8 图谱前端页面

页面功能：

```text
图谱画布
节点搜索
节点类型过滤
边权重过滤
社区颜色
节点详情面板
邻居高亮
点击打开 Wiki 页面
```

推荐布局：

```text
左侧：过滤条件
中间：图谱画布
右侧：节点详情 / 关联页面 / 来源资料
```

---

## 3.9 Review 审核模块

### 3.9.1 目标

LLM 自动生成内容可能存在：

```text
幻觉
引用缺失
重复页面
概念归类错误
内容冲突
低置信度总结
```

Review 模块用于把这些问题暴露给人工处理。

---

### 3.9.2 Review 类型

```text
possible_hallucination
missing_source
source_conflict
duplicate_page
low_confidence
schema_violation
weak_relation
knowledge_gap
```

---

### 3.9.3 数据表 review_items

```sql
CREATE TABLE review_items (
    id UUID PRIMARY KEY,
    project_id UUID NOT NULL REFERENCES projects(id),
    page_id UUID REFERENCES wiki_pages(id),
    source_id UUID REFERENCES sources(id),
    item_type VARCHAR(100) NOT NULL,
    title TEXT NOT NULL,
    description TEXT,
    severity VARCHAR(50) NOT NULL,
    status VARCHAR(50) NOT NULL,
    suggestion JSONB,
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL
);
```

severity：

```text
low
medium
high
critical
```

status：

```text
open
accepted
rejected
fixed
ignored
```

---

## 3.10 Review 接口

### 获取审核项

```http
GET /api/projects/{project_id}/review-items
```

### 处理审核项

```http
POST /api/review-items/{item_id}/action
```

请求：

```json
{
  "action": "fixed",
  "comment": "已补充来源引用"
}
```

action：

```text
accept
reject
fix
ignore
merge
```

---

## 3.11 阶段验收标准

1. 可以解析 Wiki 页面中的 `[[wikilink]]`；
2. 可以生成 graph_nodes；
3. 可以生成 graph_edges；
4. 可以计算四信号边权重；
5. 可以执行 Louvain 社区检测；
6. 前端可以展示图谱；
7. 点击节点可以跳转 Wiki 页面；
8. 可以生成 Review items；
9. 可以处理 Review items；
10. 图谱可以手动重建。

---

# 阶段 4：Deep Research、MCP 与企业化阶段

## 4.1 阶段目标

在已有知识库基础上，增强外部研究、AI Agent 接入、多人协作、权限、审计和部署能力。

核心能力：

```text
Deep Research
联网搜索
网页抓取
MCP Server
用户登录
角色权限
项目权限
审计日志
企业部署
```

---

## 4.2 Deep Research 模块

### 4.2.1 目标

基于已有知识库自动发现：

```text
知识空白
冲突观点
薄弱页面
缺少来源的页面
跨社区惊奇连接
需要补充调研的问题
```

---

### 4.2.2 技术选型

| 能力     | 技术                             |
| ------ | ------------------------------ |
| 搜索 API | Tavily / SerpApi / SearXNG     |
| 网页抓取   | Playwright                     |
| 正文提取   | trafilatura / readability-lxml |
| LLM 总结 | LiteLLM                        |
| 任务队列   | Celery                         |
| 资料入库   | 复用 Source / Ingest 流程          |

---

### 4.2.3 Deep Research 流程

```text
用户选择主题 / 系统自动发现空白
  ↓
生成搜索 query
  ↓
调用搜索 API
  ↓
抓取网页内容
  ↓
正文清洗
  ↓
创建 external source
  ↓
进入文档解析和 LLM ingest 流程
  ↓
生成补充 Wiki 页面
  ↓
生成 Review item
```

---

### 4.2.4 数据表 research_tasks

```sql
CREATE TABLE research_tasks (
    id UUID PRIMARY KEY,
    project_id UUID NOT NULL REFERENCES projects(id),
    title TEXT NOT NULL,
    query TEXT NOT NULL,
    status VARCHAR(50) NOT NULL,
    result JSONB,
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL
);
```

---

### 4.2.5 接口

```http
POST /api/projects/{project_id}/research-tasks
GET  /api/projects/{project_id}/research-tasks
GET  /api/research-tasks/{task_id}
POST /api/research-tasks/{task_id}/run
```

---

## 4.3 MCP Server 模块

### 4.3.1 目标

让外部 AI Agent 可以访问本系统知识库。

典型调用方：

```text
Claude Desktop
Cursor
Codex
自研 Agent
运维助手
问题单助手
```

---

### 4.3.2 MCP 工具设计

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

---

### 4.3.3 MCP 工具示例

#### search_wiki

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

---

## 4.4 用户与权限模块

### 4.4.1 角色设计

```text
admin：系统管理员
project_owner：项目负责人
editor：可编辑 Wiki
viewer：只读
reviewer：审核人员
```

---

### 4.4.2 权限范围

```text
系统级权限
项目级权限
资料级权限
页面级权限，可选
操作级权限
```

---

### 4.4.3 数据表 users

```sql
CREATE TABLE users (
    id UUID PRIMARY KEY,
    username VARCHAR(100) NOT NULL UNIQUE,
    email VARCHAR(200) UNIQUE,
    password_hash TEXT NOT NULL,
    status VARCHAR(50) NOT NULL,
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL
);
```

### project_members

```sql
CREATE TABLE project_members (
    id UUID PRIMARY KEY,
    project_id UUID NOT NULL REFERENCES projects(id),
    user_id UUID NOT NULL REFERENCES users(id),
    role VARCHAR(50) NOT NULL,
    created_at TIMESTAMP NOT NULL
);
```

---

## 4.5 审计日志模块

记录关键操作：

```text
登录
上传文件
删除文件
启动摄入
编辑 Wiki
删除 Wiki
修改权限
导出数据
调用 MCP
执行 Deep Research
```

数据表可以复用：

```text
operation_logs
```

---

## 4.6 企业部署架构

```text
┌──────────────────────┐
│        Nginx          │
└──────────┬───────────┘
           │
┌──────────▼───────────┐
│      Frontend         │
│ Next.js / Static Web  │
└──────────┬───────────┘
           │
┌──────────▼───────────┐
│      FastAPI API      │
└─────┬──────────┬─────┘
      │          │
┌─────▼───┐ ┌────▼────┐
│Postgres │ │ Redis   │
└─────┬───┘ └────┬────┘
      │          │
┌─────▼──────────▼────┐
│      Celery Worker   │
└─────┬───────────────┘
      │
┌─────▼───────────────┐
│ MinIO / S3 / OSS     │
└─────────────────────┘
```

---

## 4.7 阶段验收标准

1. 可以发起 Deep Research；
2. 可以抓取网页并生成 Wiki；
3. 可以通过 MCP 搜索知识库；
4. 用户可以登录；
5. 项目支持成员和角色；
6. 普通用户不能访问无权限项目；
7. 操作日志完整记录；
8. Docker Compose 可以部署完整服务；
9. Worker 可以横向扩展；
10. 文件可以存储到 MinIO。

---

# 阶段 5：增强优化阶段

## 5.1 阶段目标

提升系统的稳定性、可维护性、检索质量和用户体验。

---

## 5.2 质量增强

### LLM 输出质量

增强点：

```text
结构化 JSON 输出
Pydantic 校验
失败自动重试
Prompt 版本管理
模型结果对比
引用强约束
低置信度标记
```

### 文档解析质量

增强点：

```text
复杂 PDF 自动识别
OCR 自动 fallback
表格结构化抽取
图片 caption 缓存
多栏论文优化
```

---

## 5.3 搜索质量增强

增强点：

```text
Hybrid Search 权重调节
Rerank 模型
图谱扩展
页面权威度
人工审核加权
最近修改加权
```

搜索排序公式示例：

```text
final_score =
  keyword_score * 0.3
+ vector_score * 0.4
+ graph_score * 0.2
+ review_score * 0.1
```

---

## 5.4 性能优化

优化点：

```text
大文件分块解析
任务队列限流
Embedding 批处理
LLM 请求缓存
图谱增量更新
搜索索引增量更新
前端虚拟列表
图谱大节点聚合
```

---

## 5.5 备份恢复

需要支持：

```text
项目导出
项目导入
数据库备份
文件存储备份
Wiki Markdown 导出
Obsidian Vault 导出
```

---

## 5.6 阶段验收标准

1. 大文件解析不卡死主服务；
2. LLM 失败有重试机制；
3. Embedding 支持批量生成；
4. 搜索质量明显优于单纯关键词；
5. 项目可以导出为 Markdown Wiki；
6. 系统可以从备份恢复；
7. 前端大列表和大图谱不卡顿；
8. 有基础监控指标。

---

# 总体开发优先级

## MVP 优先级

第一优先级：

```text
项目管理
文件上传
文档解析
LLM 两步摄入
Wiki 页面生成
Wiki 页面查看编辑
```

第二优先级：

```text
关键词搜索
向量搜索
Chat 问答
引用来源
```

第三优先级：

```text
知识图谱
Review 审核
图谱扩展搜索
```

第四优先级：

```text
Deep Research
MCP Server
权限系统
企业部署
```

---

# 推荐迭代计划

## 第 1 个版本：0.1 MVP

目标：

```text
能上传文档，能生成 Wiki，能查看编辑。
```

包含：

```text
项目管理
Source 管理
PDF / DOCX / MD 解析
LLM 两步摄入
Wiki 页面管理
任务状态
```

---

## 第 2 个版本：0.2 Search + Chat

目标：

```text
能搜索知识库，能基于知识库问答。
```

包含：

```text
关键词搜索
向量搜索
混合搜索
Chat
引用来源
聊天记录
```

---

## 第 3 个版本：0.3 Graph + Review

目标：

```text
能看到知识关系，能审核 LLM 生成内容。
```

包含：

```text
wikilink 解析
图谱构建
四信号边权重
Louvain 社区
Review items
```

---

## 第 4 个版本：0.4 Enterprise Ready

目标：

```text
能团队使用，能接入外部 AI 工具。
```

包含：

```text
用户登录
项目权限
MCP Server
Deep Research
审计日志
Docker Compose 部署
MinIO 文件存储
```

---

# 最终技术组合建议

## 前端

```text
Next.js
React
TypeScript
Tailwind CSS
shadcn/ui
TanStack Query
Zustand
Milkdown 或 TipTap
sigma.js
```

## 后端

```text
FastAPI
Pydantic
SQLAlchemy
Alembic
PostgreSQL
Redis
Celery
LiteLLM
```

## 文档解析

```text
PyMuPDF
Docling
python-docx
pandas
openpyxl
Pillow
PaddleOCR 可选
```

## 检索

```text
PostgreSQL Full Text Search
pgvector
可选 Qdrant / LanceDB
```

## 图谱

```text
NetworkX
python-louvain
sigma.js
```

## 企业化

```text
MinIO
Nginx
Docker Compose
FastMCP
Authlib / fastapi-users
```
