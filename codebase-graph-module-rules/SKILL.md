---
name: codebase-graph-module-rules
description: Use this skill when a user provides a feature description or module name and needs Graphify-backed detailed rules, links, sorting, flows, test coverage, or module rule diffs; triggers include 模块业务规则、功能规则梳理、线索包规则、模块规则变更 and feature business rules.
---

# 模块图谱化业务规则

针对用户指定的需求或功能模块，复用或建立 Graphify 图谱并逐行复核源码与暗逻辑，输出详细规则、依赖链路、排序细则、流程图与可追溯测试矩阵。**仅分析和写文档，不改动业务系统。**

## 适用边界与模式

- **专项深挖模式**：梳理单一模块或复杂机制（排序、限额、状态机、分发、结算、审批、风控）的完整规则与 P0/P1 测试矩阵。
- **增量 Diff 模式**：基于 `git diff` / 变更文件清单，刷新本模块受影响规则并产出《模块规则变更影响单》。
- **不适用**：无单模块边界的全项目盘点请路由至 `codebase-graph-business-rules`（两者共享 `<MOD>` 编号与 `graphify-out/graph.json`）。

## 执行步骤

1. 先读 [5 阶段执行规范](prompts/codebase-graph-module-rules.md)，完成摸底、术语拆解与全项目基线衔接。
2. 按 [模块图谱检索、多语言映射与边界判定](references/module-discovery.md) 运行邻域与路径查询（无 Graphify 时按规范降级）。
3. 对照 [单模块隐式规则与暗逻辑必查清单](references/hidden-rules-checklist.md) 深度复核源码、SQL/ORM、配置、排序空值/并列键与并发回滚。
4. 按 [专项文档、测试与账本契约](references/module-document-contract.md) 与 [黄金样板示例](examples/module-rules-example.md) 写作（明确要求时附加 CSV/JSON 账本）。
5. 交付前必须运行文档质量门禁：`python3 scripts/verify_rules_doc.py --doc <输出路径> --repo <项目根> --mode module`，校验行号真实性、章节完整性、Mermaid 与规则-测试覆盖率。

## 红线约束

- 图谱只定位，源码/SQL/配置确认事实；未读源码不得下结论。
- 绝不混用资格过滤、候选排序与运行时控制；无最终唯一键时绝不声称并列顺序稳定。
- 绝不调用真实下游、泄露凭据或绝对本机路径；绝不把静态校验写成生产/集成已验证。
