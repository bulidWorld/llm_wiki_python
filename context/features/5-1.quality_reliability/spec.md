# 5-1 Quality Reliability

## 目标

提升 LLM 输出、文档解析和任务执行的可靠性，减少无效生成、解析失败和不可诊断错误。

## 用户场景

1. 作为用户，我希望 LLM 输出结构稳定，失败时系统能重试或给出清晰错误。
2. 作为用户，我希望复杂 PDF、图片和表格尽可能被正确解析。
3. 作为开发者，我希望 prompt 有版本管理，便于比较和回滚。
4. 作为审核人员，我希望低置信度内容被标记。

## LLM 输出质量增强

```text
结构化 JSON 输出
Pydantic 校验
失败自动重试
Prompt 版本管理
模型结果对比
引用强约束
低置信度标记
```

## 文档解析质量增强

```text
复杂 PDF 自动识别
OCR 自动 fallback
表格结构化抽取
图片 caption 缓存
多栏论文优化
```

## 验收标准

1. LLM JSON 校验失败可以自动重试。
2. Prompt 有版本标识。
3. LLM 输出缺少引用时会生成 Review item。
4. 复杂 PDF 可以 fallback 到高级 parser 或 OCR。
5. 图片 caption 可以按 sha256 缓存。
6. 任务错误足够诊断。

