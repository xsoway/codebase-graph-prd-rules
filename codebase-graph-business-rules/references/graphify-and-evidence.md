# 图谱操作、多语言映射与证据边界

## 1. 建图与新鲜度校验 SOP

1. **确认代码根与排除清单**：排除 `target/`、`build/`、`dist/`、`node_modules/`、`vendor/`、`.venv/`、生成代码目录及测试 mock 数据目录，不纳入事实分析。
2. **校验已有图谱新鲜度**：若存在 `graphify-out/graph.json`，对比其更新时间/记录的 commit 与当前源码最新提交（如 `git log -1 --format="%H %ci"`）及目标目录覆盖范围；若源码有变更或未覆盖目标目录，必须重建或增量刷新。
3. **标准构建与查询顺序**：
   - 建图：对最小完整源码范围运行 Graphify 构建，记录命令、耗时（或节点/边规模）与排除目录，写入成稿的“范围与证据边界”。
   - 邻域查询（`query`）：先以入口点、核心领域词、关键表名查邻域，确认核心类/函数/文件。
   - 路径查询（`path`）：从入口到持久层/外部客户端做路径追踪，验证 `触发 → 编排 → 决策 → 存储/缓存/日志 → 外部边界` 候选链路。
4. **降级策略（Fallback）**：
   - 若当前环境未安装 Graphify、CLI 报错或目标语言不受 AST 图谱支持，**不得跳过结构梳理**，应降级为 `rg` / AST 符号检索 + 显式调用链手工建表（记录入口 → 服务 → 数据/外部依赖关系），并在“范围与证据边界”中明确标注：`图谱状态：已降级为静态符号检索（原因：...）`。

## 2. 语义提取边界

语义图谱可补充 `INFERRED` 关系，但**仅在用户当次明确提供/授权的凭据可用时执行**。凭据只可在进程环境中存在，绝不写入源码、文档、Skill、shell 配置或日志输出。无可用凭据时继续结构图谱 + 源码复核，并在证据边界如实报告该限制。

## 3. 多语言符号映射参考

| 架构角色 | Java / Spring | Go | TypeScript / Node | Python |
|---|---|---|---|---|
| 同步入口 | `@RestController`, `@RequestMapping`, Dubbo/gRPC Service | `http.HandleFunc`, Gin/Echo Router, gRPC Server | Express/NestJS Controller, GraphQL Resolver | FastAPI/Flask/Django View |
| 异步/定时入口 | `@KafkaListener`, `@RocketMQMessageListener`, `@Scheduled`, XXL-Job | `cron`, MQ Consumer goroutine | BullMQ/RabbitMQ Consumer, `node-cron` | Celery Task, APScheduler, Kafka Consumer |
| 切面/中间件 | `@Aspect`, `HandlerInterceptor`, `Filter`, `@Transactional` | HTTP/gRPC Middleware, `defer` | NestJS Guard/Interceptor/Pipe, Express Middleware | Decorator, Middleware, Context Manager |
| 持久层/SQL | MyBatis `*Mapper.java` + `*Mapper.xml`, JPA Repository | GORM/sqlx/sqlc, `*.sql` | Prisma/TypeORM/Knex Repository | SQLAlchemy/Django ORM, raw SQL |
| 配置与开关 | `application*.yml`, `@Value`, `@ConfigurationProperties`, Apollo/Nacos | `config.yaml`, Viper, `os.Getenv` | `.env`, `config/*.ts`, LaunchDarkly/Unleash | `settings.py`, `os.getenv`, Pydantic Settings |

## 4. 证据等级矩阵

| 等级 | 标记 | 可写结论 | 不可写结论 |
|---|---|---|---|
| 源码/SQL/配置已复核 | `源码确认` / `SQL确认` / `配置默认值` | 当前实现的条件、顺序、字段、调用与副作用 | 线上动态覆盖值、外部系统最终结果 |
| 图谱 EXTRACTED | `图谱EXTRACTED` | 可作为定位和调用关系线索 | 未读源码实现的业务规则 |
| 图谱 INFERRED | `INFERRED待确认` | 标为待源码确认的候选关系 | 已确认调用或业务合同 |
| 注释/日志/字段名 | `注释/命名推测` | 补充业务意图或标记“注释与实现冲突” | 独立业务事实 |
| 运行结果 | `运行观测` | 该环境、配置和输入下的实际观测 | 未覆盖场景或生产环境的普遍保证 |
