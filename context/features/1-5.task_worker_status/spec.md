# 1-5 Task Worker Status

## 目标

实现异步任务模型、Worker 执行和任务状态查询，让解析、图片提取、LLM 摄入、索引构建等耗时操作不阻塞 API。

## 用户场景

1. 作为用户，我上传文件后可以看到解析任务进度。
2. 作为用户，我发起 Wiki 生成后可以看到摄入任务状态。
3. 作为用户，我可以知道任务失败的原因。
4. 作为系统，我可以统一管理 parse、ingest、extract_images、generate_wiki 等任务。

## 任务类型

```text
parse_source
ingest_source
generate_wiki
extract_images
```

后续扩展：

```text
build_embeddings
rebuild_graph
deep_research
export_project
```

## 状态

```text
pending
running
success
failed
cancelled
```

## 用户可见信息

- 任务类型。
- 当前状态。
- 进度百分比。
- 当前消息。
- 关联项目。
- 关联资料。
- 错误信息。
- 创建时间和更新时间。

## API 场景

```http
GET /api/projects/{project_id}/tasks
GET /api/tasks/{task_id}
POST /api/tasks/{task_id}/cancel
```

## 验收标准

1. API 可以创建任务记录。
2. Worker 可以领取并执行任务。
3. 任务进度可以更新。
4. 任务成功后 status 为 success。
5. 任务失败后 status 为 failed 并保存 error_message。
6. 前端项目首页可以显示最近任务状态。
7. 资料管理页可以显示资料关联任务。

