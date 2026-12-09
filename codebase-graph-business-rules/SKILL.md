---
name: codebase-graph-business-rules
description: Use this skill when a user asks to scan project code, build a Graphify graph, and produce whole-project business rules or incremental rule changelogs; triggers include 项目业务规则、全量功能梳理、代码建图谱、规则增量更新 and codebase business rules.
---

# 全项目图谱化业务规则

从项目源码建立 Graphify 图谱、复核源码与暗逻辑，输出面向产品/运营/QA 的可追溯全量业务规则文档。**仅分析和写文档，未经另行授权不改业务代码、数据或外部系统。**

## 适用边界与模式

- **全量模式**：扫描整个项目，梳理全部业务模块、实体/状态、端到端链路、规则表与测试矩阵。
- **增量 Diff 模式**：给定 `git diff` / PR / 变更文件集，仅刷新受影响模块并产出《规则变更影响单》。
- **不适用**：只深挖单一明确模块时，请路由至 `codebase-graph-module-rules`（两者共享 `<MOD>` 编号与 `graphify-out/graph.json`）。

## 执行步骤

1. 先读 [5 阶段执行规范](prompts/codebase-graph-business-rules.md)，完成摸底、缺口与模式判定。
2. 按 [图谱操作、多语言映射与证据边界](references/graphify-and-evidence.md) 建图或校验新鲜度（无 Graphify 时按降级策略执行）。
3. 逐模块对照 [隐式规则与暗逻辑必查清单](references/hidden-rules-checklist.md) 复核源码、SQL/ORM、配置与异步机制。
4. 按 [文档、测试与账本契约](references/document-contract.md) 与 [黄金样板示例](examples/project-rules-example.md) 写作（≤8 模块单文件，>8 模块分章落盘；明确要求时附加 CSV/JSON 账本）。
5. 交付前必须运行文档质量门禁：`python3 scripts/verify_rules_doc.py --doc <输出路径> --repo <项目根> --mode business`，校验行号真实性、章节完整性、Mermaid 与规则-测试覆盖率。

## 红线约束

- 图谱只导航，源码确认事实；绝不把 `INFERRED` 边或注释直接写成已确认规则。
- 绝不混用资格过滤、候选排序与运行时控制；绝不省略模块或编造行号。
- 绝不输出凭据或绝对本机路径；绝不把静态门禁通过写成线上/集成测试已通过。
