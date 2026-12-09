# 模块图谱检索、多语言映射与边界判定

## 1. 术语拆解与候选定位

将用户自然语言需求拆解为 6 类检索词：**业务名、领域对象、核心动作、状态值、外部系统、可能的表/字段名**。

## 2. 图谱复用、新鲜度与降级 SOP

1. **复用全项目图谱**：若已有 `codebase-graph-business-rules` 生成的 `graphify-out/graph.json`，先检查其新鲜度（对比最新 `git log -1` 提交）与是否覆盖目标模块源码；未过期则直接复用，并沿用既有模块简称 `<MOD>` 与 `BR-<MOD>-NNN` 编号。
2. **邻域与路径查询**：
   - 先用业务词/候选符号运行 `query`，定位同步入口、消息消费者、定时任务、核心服务、比较器/规则引擎、持久层与外部客户端。
   - 再从每个入口向持久层/下游客户端运行 `path`，确认最小完整链路：`触发入口 → 编排服务 → 资格/排序/控制决策 → 持久化或缓存 → 日志/状态 → 外部调用`。
3. **降级策略（Fallback）**：若 Graphify 未安装、执行失败或语言不受支持，降级为 `rg` / AST 符号检索并手工列出调用链表，在“范围与证据边界”中显式声明降级原因。
4. **节点缺失处理**：链路中任一节点未找到源码证据（如调度表达式托管在外部平台、下游协议未开放），必须写入“信息缺口/待确认”，禁止按名称猜测。

## 3. 多模块歧义判定

若同一业务词命中多个模块，优先依据**调用路径连通性**与**主写领域实体**划定边界；若仍无法唯一确定，必须先列出候选模块列表及差异，并在文档开头标注待确认范围，绝不把多个无关模块的规则混写。

## 4. 多语言模块入口与核心组件映射

| 角色 | Java / Spring | Go | TypeScript / Node | Python |
|---|---|---|---|---|
| 入口/触发 | `@RestController`, `@KafkaListener`, `@Scheduled` | Gin/gRPC Handler, `cron`, Consumer | NestJS Controller, Queue Worker | FastAPI/Django View, Celery Task |
| 排序/规则 | `Comparator`, `Stream.sorted`, SQL `ORDER BY` | `sort.Slice`, SQL `ORDER BY` | `Array.prototype.sort`, ORM `orderBy` | `sorted(key=...)`, SQL `ORDER BY` |
| 缓存/锁 | `RedisTemplate`, Redisson Lock | `go-redis`, `sync.Mutex` | `ioredis`, Redlock | `redis-py`, `threading.Lock` |
| 持久层 | `*Mapper.java` + `*Mapper.xml`, JPA | GORM/sqlx, `*.sql` | Prisma/TypeORM | SQLAlchemy/Django ORM |
| 配置与开关 | `application*.yml`, `@Value`, Nacos/Apollo | Viper, `os.Getenv` | `.env`, `config/*.ts` | `settings.py`, `os.getenv` |
