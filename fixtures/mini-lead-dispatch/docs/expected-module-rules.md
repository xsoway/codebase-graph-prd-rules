# 线索包派发与排序（`LEAD`）模块业务规则专项说明（Fixture 基准稿）

## 1. 范围与证据边界

- **目标范围**：`app/dispatch.py`、`app/config.yaml`、`sql/schema.sql`。
- **图谱状态**：已降级为静态符号检索（原因：CI 最小样例环境未安装 Graphify），全部规则已逐行复核源码与 DDL。
- **已知事实 / 信息缺口 / 冲突**：
  - 信息缺口：外部 `push_downstream` 接口的幂等性与超时时间由调用方注入，本仓未包含其实现。
  - 实现冲突：`app/dispatch.py:36` 注释称“Sort candidates by conversion score descending”，实际代码按 `priority` 降序、未读取 `score` 字段（已标 `⚠️ 注释与实现不符`）。

## 2. 模块定义与关系图

```mermaid
flowchart LR
  IN["调用入口 dispatch_lead()"] --> F["资格过滤 filter_eligible_packages()"]
  F --> S["候选排序 sort_candidates()"]
  S --> D{"24h 去重检查 is_duplicate()"}
  D -->|命中去重| NEXT["跳过，尝试下一候选"]
  D -->|未重复| Q["预扣 sent_today += 1"]
  Q --> PUSH["外部推送 push_downstream()"]
  PUSH -->|异常或返回False| RB["回滚 sent_today -= 1，继续下一候选"]
  PUSH -->|成功| EX{"sent_today >= daily_quota?"}
  EX -->|是| DONE1["状态置为 EXHAUSTED 并返回 package_id"]
  EX -->|否| DONE2["保持 ACTIVE 并返回 package_id"]
```

## 3. 核心实体与状态迁移矩阵

| 当前状态 | 触发事件/入口 | 前置条件 | 目标状态 | 落库/缓存/事件副作用 | 失败回滚行为 | 源码来源 |
|---|---|---|---|---|---|---|
| `ACTIVE` | `dispatch_lead()` 派发成功 | `sent_today + 1 >= daily_quota` | `EXHAUSTED` | 内存对象 `sent_today` 递增且 `status` 置为 `EXHAUSTED` | `push_downstream` 抛异常或返回 `False` 时回滚 `sent_today -= 1`，状态维持 `ACTIVE` | `app/dispatch.py:61-74` |

## 4. 三层业务规则表

| 规则 ID | 规则层级 | 触发条件（业务语言） | 执行动作/结果 | 例外与兜底 | 关联配置键与默认值 | 证据等级 | 源码来源 |
|---|---|---|---|---|---|---|---|
| `BR-LEAD-001` | 资格过滤 | 线索包 `is_deleted == 0`、`status == 'ACTIVE'` 且 `sent_today < daily_quota` | 允许进入候选集合，否则剔除 | 无 | 无 | 源码确认 | `app/dispatch.py:25-33` |
| `BR-LEAD-002` | 候选排序 | 存在多个合格线索包 | 按 `priority` 降序、`created_at` 升序排列 | ⚠️ 注释与实现不符：注释写按 `score` 降序，代码实际按 `priority` 降序 | `DISPATCH_NULL_PRIORITY_DEFAULT=0` (`app/config.yaml:2`) | 源码确认 | `app/dispatch.py:36-46` |
| `BR-LEAD-003` | 运行时控制 | 同一手机号哈希在去重窗口内已派发给该线索包 | 跳过当前候选，继续尝试排序后的下一个线索包 | 数据库另有同日联合唯一键 `uk_pkg_phone_date` 兜底 | `DISPATCH_DEDUP_TTL_HOURS=24` (`app/config.yaml:3`) | 源码确认 / SQL确认 | `app/dispatch.py:57-59`, `sql/schema.sql:18` |
| `BR-LEAD-004` | 运行时控制 | 下游推送 `push_downstream()` 抛出异常或返回 `False` | 回滚本次预扣的 `sent_today -= 1`，继续尝试下一候选 | 若全部候选均失败或去重跳过，返回 `None` | `dispatch.max_retry_on_timeout=0` (`app/config.yaml:4`) | 源码确认 | `app/dispatch.py:61-76` |

## 5. 排序规则细则表

| 序号 | 排序字段/表达式 | 方向 | Null/空值规则 | 并列(Tie-breaker)行为 | 执行位置 | 后置过滤/截断 | 源码来源 |
|---|---|---|---|---|---|---|---|
| 1 | `priority` | DESC | `None` 按 `DEFAULT_NULL_PRIORITY`（默认 `0`）处理 | 相同进入序号 2 | 内存 `sorted()` | 排序后逐个检查去重与下游推送，首个推送成功即终止返回 | `app/dispatch.py:39-46` |
| 2 | `created_at` | ASC | 字符串直接比较，未处理 `None` | **无最终唯一键（如 `package_id`），并列顺序依赖输入列表顺序（Python Timsort 稳定排序）** | 内存 `sorted()` | 同序号 1 | `app/dispatch.py:39-46` |

## 6. P0/P1 测试矩阵

| 用例 ID | 关联规则 ID | 优先级 | 场景类型 | 前置数据与配置 | 操作步骤 | 预期结果与可观察证据 | 外部桩/未执行说明 |
|---|---|---|---|---|---|---|---|
| `TC-LEAD-001` | `BR-LEAD-001` | P0 | 边界值 | 4 个包：软删除、`PAUSED`、`sent_today == daily_quota`、以及 1 个有效余量=1 的包 | 调用 `dispatch_lead()` | 仅第 4 个包进入排序并被返回 | 静态基准稿，未实跑 |
| `TC-LEAD-002` | `BR-LEAD-002` | P0 | 组合条件 | 包 A `priority=None, score=99`、包 B `priority=1, score=10`、包 C `priority=1` 更早 `created_at` | 调用 `sort_candidates()` | 返回顺序为 C → B → A（证明按 `priority` 而非 `score`，且 `None` 兜底为 `0`） | 静态基准稿，未实跑 |
| `TC-LEAD-003` | `BR-LEAD-003` | P0 | 并发/幂等 | 排序首位包命中 `is_duplicate() == True`，次位包未重复 | 调用 `dispatch_lead()` | 跳过首位，成功派发给次位包 | 需桩模拟去重与 DB 唯一键 |
| `TC-LEAD-004` | `BR-LEAD-004` | P0 | 异常回滚 | 首位包下游推送抛异常，次位包推送成功且达到配额上限 | 调用 `dispatch_lead()` | 首位包 `sent_today` 回滚复原；次位包返回成功且 `status == 'EXHAUSTED'` | 需桩模拟下游异常 |

## 7. 待确认项与代码追溯

- **待确认**：确认排序逻辑应保留代码实现（`priority`）还是修复为注释描述（`score`）（`app/dispatch.py:36-46`）；确认 `created_at` 并列时是否补充 `package_id ASC`；确认线上环境变量 `DISPATCH_NULL_PRIORITY_DEFAULT` 与 `DISPATCH_DEDUP_TTL_HOURS` 实际值。
- **代码追溯**：`app/dispatch.py:9-10`、`app/dispatch.py:25-76`、`app/config.yaml:1-4`、`sql/schema.sql:2-19`。

## 8. 验证记录

- 静态门禁：通过 `verify_rules_doc.py --doc fixtures/mini-lead-dispatch/docs/expected-module-rules.md --repo fixtures/mini-lead-dispatch --mode module --strict-coverage`。
- 未执行边界：真实外部下游接口、真实数据库唯一键并发冲突与线上环境变量配置未执行验证。
