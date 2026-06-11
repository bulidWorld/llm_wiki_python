# 3-3 Review Items

## 目标

将 LLM 生成内容中的潜在问题暴露给人工处理，降低幻觉、重复、缺引用和错误归类带来的风险。

## 用户场景

1. 作为审核人员，我可以查看项目中的待审核项。
2. 作为审核人员，我可以按类型、严重程度和状态筛选审核项。
3. 作为审核人员，我可以处理审核项：接受、拒绝、修复、忽略或合并。
4. 作为系统，我可以在 LLM 摄入、图谱构建和知识空白检测时生成审核项。

## Review 类型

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

## 严重程度

```text
low
medium
high
critical
```

## 状态

```text
open
accepted
rejected
fixed
ignored
```

## API 场景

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

## 验收标准

1. 可以生成 Review items。
2. 用户可以查看审核项列表。
3. 用户可以按类型、严重程度、状态筛选。
4. 用户可以处理审核项。
5. 处理动作会更新状态。
6. 审核项可以关联 Wiki 页面或 Source。
7. 处理动作会记录操作日志。

