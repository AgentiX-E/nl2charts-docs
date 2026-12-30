# Wave 7 设计：标准可观测性（OTEL）、管线节点回调与 microglia 宿主侧集成

**日期**：2026-12-30 · **作者**：Lambertyan · **状态**：设计定稿，待按 R470–R476 实施（本轮零模型调用，¥0）

**基线**：`AgentiX-E/nl2charts` `8e08ac8`（round 469 收尾，10 包 / 522 测试文件 / 13,494 passed，publish-ready）；`AgentiX-E/nl2charts-docs` `b98041b`；`AgentiX-E/microglia` `d7b1744`（R480，三包版本均为 1.0.0 的源码）；`AgentiX-E/microglia-docs` `467cf86`（R485）。

**适用范围**：本文件回答三个问题，并给出可直接排期的实现与验收计划：① 是否应提供 OTEL metrics/traces/logs 并支持宿主自定义 tags/dimensions；② 是否应提供管线关联节点的 callback 接入点；③ 是否应以及以何种方式在不耦合 microglia 的前提下集成其能力。所有结论都遵守既有铁律：产品包不导入 microglia/cortex、不携带其词汇；零模型调用路径保持零调用与逐字节不变；TDD 先行；四维覆盖率每维 ≥95%；不写死参数；预算可预计。

---

## 0. 结论先行

| 问题 | 结论 | 最关键的设计判断 |
| --- | --- | --- |
| 1. OTEL metrics/traces/logs + 宿主自定义 tags/dimensions | **应该提供，且应作为一等公共契约** | 以 `spec` 的事件契约作为唯一事实源，`@agentix-e/nl2charts-spec` 保持零 OTEL 依赖；新增可选第 11 包 `@agentix-e/nl2charts-otel` 做标准映射（仅依赖 `@opentelemetry/api`，日志 API 为可选 peer）。宿主自定义维度作为事件的独立 `dimensions` 字段进入，**与库内 `attrs` 物理隔离**；metrics 只按宿主显式允许列表聚合，默认不改既有快照形状；OTEL 侧天然支持按属性 filtering/aggregation。 |
| 2. 管线节点 callback API | **应该提供，但要分成「观察平面」与「干预平面」** | 观察回调（trace/node/validation/failure/result/finish）同步、隔离、吞异常、绝不改行为；干预回调只在少数有明确返回契约的缝隙（`prompt.augment`、`repair.hint`）异步等待，返回 `PromptAugment` / 提示文本，空结果时提示逐字节不变。回调不能改 SQL、守卫判决、结果行或语义模型定义。现有 `onTraceStart` / `recallOnFailure` 保留并映射到新链，避免破坏性迁移。 |
| 3. 以通用契约集成 microglia | **应该，但只能宿主侧、可选、零耦合，且当前不应再开付费准确率臂** | microglia 1.0.0 是 headless 反馈飞轮库：`recall` / `openTask` / `begin` / `complete` / 六类反馈 / `distill`。nl2charts 产品包已有的 `observability` + `onTraceStart` + `recallOnFailure` + `AskResult.traceId` 已能支持其主生命周期；新增通用回调与维度后可覆盖「校验失败、完成结果、节点级观测」而无需任何 microglia 专属接口。microglia 侧已有对本仓发布版 `@agentix-e/nl2charts-ai@1.0.0` 的宿主适配器与 seam 夹具；历史读数（P2/P3、512 题语义切片 95 vs 95、p=1.0、¥4.1548；warm-up +13 未过 16 净胜杆；其它公开榜四次无收益）说明当前召回缝隙已被证伪或关闭，付费评估不重开，只做零调用一致性夹具。 |

**一句话**：三项都应做，但全部落在「通用契约 + 可选适配器 + 宿主侧装配」上；预计 7 轮（R470–R476），串行工作量约 11.5 小时，按轨道并行后墙钟约 9.5 小时，**模型调用 0 次、直接成本 ¥0**，新增第 11 个可发布包，最终重新通过 11 包发布门禁后才允许发布新版本。

---

## 1. 现状审计

### 1.1 nl2charts 现有可观测性资产（已读源码）

| 资产 | 位置 | 已有能力 | 缺口 |
| --- | --- | --- | --- |
| 事件契约 | `packages/spec/src/observability.ts` | `EXECUTION_STAGES`（15 个闭集）、`FAILURE_CLASSES`（10 个）、`StageEvent` / `LlmCallEvent` / `TransportEvent`、`FailureEvent`、`Observer`、`ObservationSpan`、`createObserver`、`ObservabilityOptions{onEvent,onFailure}`、`MetricsCollector` / `createMetricsCollector` | 无 `trace` 生命周期事件、无 `validation` 事件、无 `callback` 错误事件、无 `dimensions`、无 `LogRecord`/`onLog`、无 W3C trace context、traceId 为进程内序号 `trace-000001`、spanId 非 W3C 格式 |
| 运行器 | `packages/core/src/runner.ts` | `RunnerConfig.observability` + 旧 `onSpan`；`guard` / `execute` 阶段；超时、截断、引擎失败事件 | 每个 `sql()` 独立 trace 且无根 span；`onSpan` 与 `observability` 双轨；无维度/回调/校验事件 |
| 问答管线 | `packages/ai/src/pipeline.ts` | `PipelineOptions.observability`、`onTraceStart`、`recallOnFailure`、`PromptOptions.knowledge`、`AskResult.traceId`；阶段 `interpret`/`plan`/`prompt`/`generate`/`guard`/`execute`/`repair`/`rewrite`/`ground`/`audit`/`retry`；`observedComplete` 统一 LLM 计数 | 只有两个点状钩子；事件不含请求/答复载荷之外的节点上下文；解析失败（`parseInterpretation` / `parsePlan` / 追问解析 / 图表选择）不产生结构化校验事件；无回调注册表、无异步超时/隔离契约 |
| 图谱管线 | `packages/ai/src/graph-ask.ts`、`graph-llm.ts` | `validate`/`plan`/`execute`/`rewrite`/`classify`/`render`/`retry` 事件；嵌套子阶段 | 同上，无回调/维度；`GraphAskOptions` 无 `callbacks` |
| 模型供应 | `packages/ai/src/provider.ts` | `TransportEvent`（每次 HTTP 尝试，含状态码/重试/耗时）；`HttpProviderOptions.observability` | provider 自己 `createObserver`，与所属 LLM span 的 trace 断开；不读写 W3C `traceparent` 头；无维度/回调 |
| 语义层 | `packages/core/src/semantic/*` | 纯规划/优化/下推/渲染，产出 `CompiledQuery`；`buildContext`/`assertTargetSupports` 在拒绝时抛 `Nl2ChartsError` | 整条编译链路零观测；语义模型校验 `validateModel`（`packages/studio/src/validate.ts`）只返回 `Diagnostic[]`，不计数；无「语义查询校验失败次数」 |
| 图表/呈现 | `packages/openui/src/adapter.ts`、`packages/chart/src/*` | `compileChart` 产出 `CompiledChart{renderable, lint, support, ir}`；不可渲染时抛 `NL2C_E_NOT_SUPPORTED` | 纯同步函数无观测上下文；`ChartIR`/lint/support 校验失败无法被宿主计数；`ResultSchema`（`spec/ir.ts`）无上报点 |
| MCP | `packages/mcp/src/ask.ts`、`graph-tools.ts`、`semantic.ts` | `AskOptions.observability` / `GraphToolOptions.observability` 透传 | 无维度/回调；工具输入校验与输出校验不计；无根 span |
| 指标收集 | `spec/observability.ts` | 阶段耗时/最大耗时、LLM 调用/token（按 purpose）、传输重试/状态码、失败按 class/code/stage | 无按维度分组、无 validation/callback 指标、无过滤/聚合查询面；`snapshot()` 全局聚合，无法回答「租户 A 的校验失败率」 |
| 指南 | `docs/guide/77-observability-metrics-and-callbacks.md` | 完整描述当前契约与「映射到 OTEL 是宿主职责」 | 设计升级后需新增指南 81/82；旧指南保持兼容并标注扩展 |

### 1.2 现有回调/契约的边界

当前「可注入」只有：`onSpan`、`observability.onEvent/onFailure`、`onTraceStart`、`recallOnFailure`、`PromptOptions.knowledge`、`DialogueContextPort`、`ConversationStore`、`RecallSource`，以及供应/嵌入/引擎端口。它们都是**观察或单点注入**，不是「处理管线每个关联节点的通用回调」。因此宿主（包括 microglia 适配器）目前只能：
- 从事件流里事后推断 attempt/失败（`test/fixtures/microglia/bridge.ts` 正是这样做的）；
- 在 `onTraceStart` 绑定一次请求元数据；
- 在失败后通过 `recallOnFailure` 返回修复提示。

无法做到：节点级前后置、在特定节点注入维度/上下文、对校验失败给出结构化回调、在结果完成时获得一次带 `traceId` 的终止回调、异步回调的超时/错误可见性，以及跨进程 trace 上下文传播。

### 1.3 microglia 审计（源码 + 文档）

| 维度 | 事实（以 clone 到的 `d7b1744` / microglia-docs `467cf86` 为准） |
| --- | --- |
| 定位 | Headless feedback flywheel library：把用户修正/评分/澄清/弃答/执行结果变成按 namespace + scope 限定的知识，下一次请求召回；无 UI、无 socket、无后台定时器、不调用宿主未配置的模型 |
| 包与分片 | `packages/microglia` / `packages/server` / `packages/ui` 均 1.0.0；`@agentix-e/microglia` 根入口导出 `protocol` + `capture`；子路径含 `/protocol`、`/evaluator`、`/capture`、`/apply`、`/distill`、`/memory`、`/memory/node`、`/transport`、`/browser`、`/eval`、`/sql`、`/store`、`/control-plane`；core/capture/apply/distill 零运行时依赖，浏览器安全 |
| 公开生命周期 | `openMicroglia({app, namespace, store, policy?, interpreter?, ...})` → `recall({task, text, scope, reasonCodes?}) → KnowledgePack` → `openTask({taskId, taskType, sessionId?})` → `task.begin({attempt, input, pack?})` → `run.complete(output)` → `run.outcome(ok, code?, detail?)` / `run.rate` / `run.edit` / `run.clarify` / `run.abstain` / `run.feedback(preference)` → `task.complete({status:'accepted'|'abandoned'|'escalated'})` → `mg.distill()`（离请求路径）；`mg.curate`、`mg.forget`、`mg.exportDataset`、`mg.exportJsonl`、`mg.close` |
| 存储端口 | `MemoryPort` 仅 7 个方法；默认 `EmbeddedMemory`（JSONL journal + 进程内词法索引）；宿主可替换实现 |
| 宿主硬规则（文档 §4.4） | ① 每个请求一个 `taskId`（跨 attempt 稳定、跨 trace 唯一）；② 激活阈值：负 outcome 约第 8 个不同 task、带理由差评约第 17 个、澄清/弃答约第 2 个；③ 每次反馈前必须先 `complete`；④ scope 匹配是不对称的；⑤ 宿主原因词表要与 `reasonCodes` 对齐；⑥ 仅在失败后、修复回合前召回（先召回实测 −3.7pp，失败后召回 0.0pp）；⑦ 无定时器；⑧ Node ≥20.11，ESM；⑨ 结构型宿主只需 `openTask` / `recall` / `run.complete` / `run.outcome` / `run.rate` / `task.complete` / `distill` / `close` |
| 已有 nl2charts 侧证据 | nl2charts 的 `test/fixtures/microglia/{bridge,recall}.ts` 以结构类型实现宿主适配器，零产品导入；历史轮次 431–434：P2 投递 10 packs；P3 fresh store 净 −2；P0 train warm-up 净 +13（p=0.0984，未过 16 净胜杆）；P1 语义修复 512 题 95 胜 95 负（p=1.0，¥4.1548），机制书面关闭；microglia 文档记录 nl2charts lane 累计 ¥44.0236，2026-12-29（R474d）无新的预注册付费候选、新钱上限 ¥0、公开榜提交暂停 |
| microglia 侧已有 nl2charts 适配 | `packages/microglia/src/eval/nl2charts-host-connector.ts` 直接用 `@agentix-e/nl2charts-ai@1.0.0` 的 `PipelineOptions`（`observability`/`onTraceStart`/`recallOnFailure`）驱动 `openTask`/`begin`/`complete`/`outcome`/`recall`/`edit`/`rate`；`nl2charts-host-pack.ts` 是宿主解释器；seam 检查脚本 `eval:nl2charts-host-lane -- --check` 用脚本化 provider 验证接线（8/8 vs 0/8，+100pp，0 次模型调用，¥0，`mode:"seam"`，不是准确率声明） |

**结论**：microglia 的能力与 nl2charts 的通用缝隙一一可映射，不需要产品侧适配代码；产品侧缺的是**通用的、带类型的回调与维度契约**，而不是 microglia 专属接口。当前没有证据支持新的付费召回臂，集成工作应聚焦「零调用、可验证、宿主侧」。

---

## 2. 问题一设计：标准 OTEL 可观测性 + 宿主自定义 tags/dimensions

### 2.1 原则

1. **单一事实源**：`spec` 的事件契约是权威语义；OTEL 是投影，不是第二套埋点。
2. **零依赖核心**：`spec/core/ai/...` 不导入 `@opentelemetry/*`；OTEL 映射只在可选包 `@agentix-e/nl2charts-otel`。
3. **关闭即零成本**：未配置 instrumentation 时不分配 trace/observer、不新增分支结果、提示与结果逐字节不变。
4. **宿主维度与库属性隔离**：宿主 `dimensions` 不覆盖库 `attrs`，库不能写宿主命名空间；`nl2charts.` / `otel.` 前缀保留。
5. **可观测性永不拖垮查询**：回调/日志/导出器抛异常一律隔离；错误本身成为可计数、可记录的诊断，而不是静默吞掉。
6. **隐私默认关闭**：默认不导出 prompt、SQL 文本、结果行、API key；内容导出必须显式开启并走 redactor。
7. **不写死参数**：限额、超时、采样、桶边界、允许列表都通过选项注入/覆盖；仅保留不可越过的安全上限。

### 2.2 分层架构

```
   host app / host SDK (OTel SDK, Prometheus, logs pipeline)
          ▲                 ▲                 ▲
          │ traces/metrics  │ logs            │ custom exporter
   ┌──────┴─────────────────┴─────────────────┴──────┐
   │ @agentix-e/nl2charts-otel (optional 11th pkg)   │
   │   EventStream -> {Tracer, Meter, Logger} mapping  │
   └──────────────────────▲──────────────────────────┘
                          │ ObservabilityOptions (.onEvent/.onFailure/.onLog)
   ┌──────────────────────┴──────────────────────────┐
   │ @agentix-e/nl2charts-spec                        │
   │   execution-observability contract v2             │
   │   trace/stage/llm/transport/validation/callback   │
   └──────▲───────────────▲───────────────▲──────────┘
          │               │               │
      core runner     ai pipeline     graph / mcp / openui / chart / studio
```

### 2.3 事件契约 v2（全部为 `spec` 纯类型，新增字段均为可选，旧字段不删）

#### 2.3.1 维度类型与规范化

```ts
export type DimensionValue = string | number | boolean;
export type Dimensions = Readonly<Record<string, DimensionValue>>;

export interface DimensionLimits {
  readonly maxKeys: number;          // default 32
  readonly maxKeyLength: number;     // default 64
  readonly maxValueLength: number;   // default 256
  readonly maxArrayItems?: number;   // reserved for future; arrays flattened by host
}
export interface DimensionPolicy extends Partial<DimensionLimits> {
  readonly reservedPrefixes?: readonly string[]; // default ['nl2charts.', 'otel.']
}
// Pure helpers (exported and unit-tested)
export function sanitizeDimensions(input: unknown, policy?: DimensionPolicy): {
  readonly dimensions: Dimensions;
  readonly dropped: readonly { readonly key: string; readonly reason: 'invalid-key' | 'reserved' | 'invalid-value' | 'too-long' | 'over-limit' }[];
};
export function mergeDimensions(...layers: readonly (Dimensions | undefined)[]): Dimensions;
export function dimensionKey(dimensions: Dimensions, keys: readonly string[]): string; // canonical sorted key=value
```

规则：
- 键：`[a-z][a-z0-9._-]{0,63}`，区分大小写按小写归一；保留前缀不可由宿主写入；单个键超过 `maxKeyLength`、值超过 `maxValueLength` 或总数超 `maxKeys` 的条目**丢弃并计数**（`nl2charts.telemetry.dimensions.dropped`），不截断（截断制造碰撞）。
- 值：仅 `string | number | boolean`；`NaN`/`Infinity` 丢弃；数字/布尔保留原类型用于属性值。数组、对象不走维度（数组由宿主提前编码为字符串）。
- 合并优先级（低→高）：资源级 `ObservabilityOptions.dimensions` → 表面构造级（同一对象即可）→ 单次请求 `dimensions`（`AskRequest.dimensions` / `SqlOptions.dimensions` / `GraphAskRequest.dimensions` / `CompileChartRequest.dimensions` / MCP server context 映射）。同键后者覆盖前者；库属性永远在 `attrs`，不参与此合并。
- 误用抛出仅在**配置期**由可选 `strictDimensions: true` 触发；默认静默丢弃+计数，保证生产路径不因标签写错而失败。

#### 2.3.2 W3C trace context 与 ID

- 决策：预览期（尚未 npm 发布）把内部 `traceId` 改为 **32 位小写十六进制**、`spanId` 改为 **16 位小写十六进制**，`traceparent` 采用 W3C 格式 `00-<traceId>-<spanId>-<flags>`；随机性由可注入 `idGenerator{ traceId(), spanId() }` 提供，默认用 `globalThis.crypto.getRandomValues`（无该 API 时回退 Math.random 并记录一次诊断）。旧 `trace-xxxxxx` 格式移除；相关 4 处测试断言同步更新，指南 77/78 写明迁移。
- 入口传播：`ObservabilityOptions.traceContext?: { readonly traceparent?: string; readonly tracestate?: string }` 与单次请求 `traceparent?: string`；`parseTraceparent(input)` 为纯函数，非法输入被忽略并计入 `nl2charts.telemetry.trace_context.invalid`，不抛错。若提供合法 `traceparent`，新请求继承其 `traceId`，根 span 的 parent 指向入站 span，无论 sampled 标志如何都遵循（采样交给宿主 OTEL SDK）。
- 出口传播：`LlmRequest` 增加可选 `trace?: ExecutionTraceCarrier`（`traceparent` + `tracestate`），`createHttpProvider` 自动注入 `traceparent`/`tracestate` HTTP 头；`RunnerConfig` 可提供 `traceHeaders?: (carrier) => Record<string,string>` 供数据库/引擎驱动透传；第三方 `LlmProvider` 可选择忽略（可选参数保持兼容）。`LlmRequest` 上新增字段不影响既有 provider 实现。

#### 2.3.3 新增事件

```ts
export type PipelineSurface =
  | 'ask' | 'conversation' | 'sql' | 'stream' | 'graph_ask' | 'graph_llm'
  | 'semantic_compile' | 'chart_compile' | 'semantic_validate'
  | 'provider' | 'mcp_tool';

export interface TraceEvent {
  readonly kind: 'trace';
  readonly phase: 'start' | 'end';
  readonly traceId: string;
  readonly spanId: string;              // root span id, format 16-hex
  readonly parentSpanId?: string;       // inbound parent span (if traceparent supplied)
  readonly surface: PipelineSurface;
  readonly startMs: number;
  readonly endMs?: number;              // on end
  readonly durationMs?: number;
  readonly status?: 'ok' | 'error' | 'refused' | 'aborted';
  readonly errorCode?: ErrorCode;
  readonly failureClass?: FailureClass;
  readonly dimensions?: Dimensions;
  readonly attrs?: EventAttrs;
}

export interface ValidationEvent {
  readonly kind: 'validation';
  readonly traceId: string;
  readonly spanId: string;
  readonly parentSpanId?: string;
  readonly stage: ExecutionStage;
  readonly validator: ValidationValidator; // closed union, see 2.8
  readonly target: 'llm_reply' | 'sql' | 'semantic_model' | 'semantic_query' | 'chart_ir' | 'result' | 'tool_input';
  readonly ok: boolean;
  readonly reason?: string;   // closed code from the validator's taxonomy
  readonly issues?: readonly { readonly code: string; readonly path?: string; readonly severity: 'error' | 'warn' }[]; // bounded <= 10
  readonly attempt?: number;
  readonly durationMs?: number;
  readonly dimensions?: Dimensions;
  readonly attrs?: EventAttrs;
}

export interface CallbackErrorEvent {
  readonly kind: 'callback';
  readonly traceId: string;
  readonly spanId?: string;
  readonly hook: string;      // e.g. 'trace.start' | 'node.generate.end' | 'prompt.augment'
  readonly errorName: string; // constructor name only
  readonly errorCode?: ErrorCode;
  readonly timeout: boolean;
  readonly dimensions?: Dimensions;
}

export type ObservabilityEvent =
  | TraceEvent | StageEvent | LlmCallEvent | TransportEvent | ValidationEvent | CallbackErrorEvent;
```

既有 `StageEvent` / `LlmCallEvent` / `TransportEvent` / `FailureEvent` 添加可选 `dimensions?: Dimensions`；`StageEvent` 的 `parentSpanId` 语义保持「顶层阶段可为空」，OTEL 适配器把空 parent 的阶段挂到 root span。

#### 2.3.4 日志契约

```ts
export type LogLevel = 'debug' | 'info' | 'warn' | 'error';
export interface LogRecord {
  readonly timestampMs: number;
  readonly level: LogLevel;
  readonly event: LogEventCode; // closed codes: 'validation.failed' | 'validation.warned' | 'llm.retry' | 'llm.error'
                                // | 'stage.failed' | 'callback.error' | 'callback.timeout' | 'trace.aborted' | 'telemetry.dropped'
  readonly message?: string;    // fixed short template only; never user/row content
  readonly traceId?: string;
  readonly spanId?: string;
  readonly stage?: ExecutionStage;
  readonly dimensions?: Dimensions;
  readonly attributes?: EventAttrs; // codes/counts only
}

export interface ObservabilityOptions {
  readonly onEvent?: (event: ObservabilityEvent) => void;
  readonly onFailure?: (failure: FailureEvent) => void;
  readonly onLog?: (record: LogRecord) => void;
  readonly dimensions?: Dimensions;
  readonly traceContext?: TraceContext;
  readonly logLevel?: LogLevel | 'off'; // default 'off' unless an adapter enables it
  readonly content?: 'none' | 'redacted' | 'full'; // default 'none'
  readonly idGenerator?: TraceIdGenerator;
  readonly limits?: { readonly dimensions?: DimensionPolicy; readonly maxLogValueChars?: number };
}
```

默认 `onLog` 关闭；启用时默认只发 `warn`/`error` 级事件码；`content:'none'` 下任何日志/事件不含问题文本、SQL、行值、schema 名；`redacted` 走宿主提供的 `redact?: (text:string)=>string`（适配包选项）；API key 永远不进入任何事件/日志（provider 只上报 `provider`/`model` id）。

### 2.4 指标语义约定

| 指标名 | 仪器类型 | 单位 | 触发事件 | 低基数属性（默认全部） |
| --- | --- | --- | --- | --- |
| `nl2charts.requests` | Counter | `{request}` | `TraceEvent phase=end` | `surface`, `status`, `dimensions`（按 metricDimensions 允许） |
| `nl2charts.request.duration` | Histogram | `ms` | `TraceEvent phase=end` | `surface`, `status` |
| `nl2charts.stage.duration` | Histogram | `ms` | `StageEvent phase=end` | `stage`, `status`, `failure_class` |
| `nl2charts.stage.failures` | Counter | `{failure}` | `StageEvent end status=error` | `stage`, `failure_class`, `error_code`, `terminal` |
| `nl2charts.requests.active` | UpDownCounter | `{request}` | `TraceEvent start/end` | `surface` |
| `nl2charts.llm.calls` | Counter | `{call}` | `LlmCallEvent` | `purpose`, `provider`, `model`, `status` |
| `nl2charts.llm.duration` | Histogram | `ms` | `LlmCallEvent` | `purpose`, `provider`, `model`, `status` |
| `nl2charts.llm.tokens` | Counter | `{token}` | `LlmCallEvent usage` | `token_type` ∈ `prompt/completion/cached_prompt/reasoning`, `purpose`, `provider`, `model` |
| `nl2charts.llm.errors` | Counter | `{error}` | `LlmCallEvent status=error` | `purpose`, `provider`, `model`, `error_code` |
| `nl2charts.transport.attempts` | Counter | `{attempt}` | `TransportEvent` | `status`, `http_status`, `retrying`, `max_attempts` |
| `nl2charts.transport.duration` | Histogram | `ms` | `TransportEvent` | `status`, `http_status` |
| `nl2charts.rows.returned` | Histogram | `{row}` | `execute` end | `engine`, `dialect`, `truncated` |
| `nl2charts.validation.checks` | Counter | `{check}` | `ValidationEvent` | `validator`, `target`, `outcome` (`pass`/`fail`), `stage` |
| `nl2charts.validation.failures` | Counter | `{failure}` | `ValidationEvent ok=false` | `validator`, `target`, `reason`, `stage` |
| `nl2charts.callback.errors` | Counter | `{error}` | `CallbackErrorEvent` | `hook`, `error_name`, `timeout` |
| `nl2charts.callback.duration` | Histogram | `ms` | async interceptor end | `hook`, `phase`, `status` |
| `nl2charts.telemetry.dropped` | Counter | `{item}` | 维度/事件丢弃 | `kind` (`dimension`/`trace_context`) |

**含义澄清**：问题中的「返回结果校验失败次数」即 `nl2charts.validation.failures`，可按 `validator` / `target` / `reason` 过滤；`nl2charts.validation.checks{outcome="fail"}` 给出与总检查数的比率。不使用 `result.validation.failures` 作为另一条指标名，避免同义指标分叉。

**指标维度与宿主标签**：
- 以上属性为低基数枚举；SQL 文本、表名、列名、问题文本、sessionId、请求 id 等不得默认进入指标属性（可进 trace span/log 或在宿主允许列表下进 `dimensions`）。
- 宿主 `dimensions` 是否进入指标由 `metricDimensions?: readonly string[] | 'all'` 控制（适配包选项），默认 `'all'` 但 `createMetricsCollector` 的进程内分组默认 `[]`（关闭）：宿主必须显式声明才能换取按维度聚合能力，防止基数爆炸。建议生产用 `['app.tenant','app.route']` 等，明确排除 request id。
- `nl2charts-otel` 直方图桶边界可配置 `histogramBuckets?: { durationMs?: number[]; tokens?: number[]; rows?: number[] }`，默认合理的毫秒/ token/行数序列并作为导出的 `DEFAULT_*_BUCKETS` 可覆盖；不写死在 mapper 内部。

### 2.5 进度内收集器的维度过滤/聚合

```ts
export interface MetricsCollectorOptions {
  /** Host dimension keys to break down by; empty means totals only (default). */
  readonly dimensionKeys?: readonly string[];
  /** Maximum distinct groups kept; default 256. Excess is counted, not allocated. */
  readonly maxGroups?: number;
}
export interface DimensionGroup {
  readonly dimensions: Dimensions; // canonical key subset
  readonly events: number;
  readonly traces: number;
  readonly stages: Readonly<Record<ExecutionStage, StageMetrics>>;
  readonly llm: LlmMetrics;
  readonly transport: TransportMetrics;
  readonly validation: ValidationMetrics;
  readonly failures: FailureMetrics;
}
export interface ExecutionMetrics {
  // ...existing fields unchanged...
  readonly validation: ValidationMetrics;   // checks/failures/byValidator/byTarget/byReason
  readonly callbacks: CallbackMetrics;      // errors/byHook/timeouts/durationMs
  readonly groups: readonly DimensionGroup[]; // [] unless dimensionKeys non-empty
  readonly overflowEvents: number;          // events whose dimension group exceeded maxGroups
}
export interface MetricsCollector {
  readonly onEvent: (event: ObservabilityEvent) => void;
  readonly snapshot: () => ExecutionMetrics;
  readonly reset: () => void;
}
```

使用示例（宿主查询侧过滤/聚合）：

```ts
const collector = createMetricsCollector({ dimensionKeys: ['app.tenant', 'app.route'] });
// pass collector as observability.onEvent (with optional onFailure)
const snap = collector.snapshot();
const tenantA = snap.groups.filter((g) => g.dimensions['app.tenant'] === 'acme');
const failures = tenantA.reduce((n, g) => n + g.validation.failures.total, 0);
```

`group` 的键由 `dimensionKey(dimensions, dimensionKeys)` 生成（排序后的 `k=v` 连接），空维度有唯一 unset 组；超过 `maxGroups` 的组不分配、只累加 `overflowEvents` 并发出 `telemetry.dropped` 诊断；`snapshot()` 返回深拷贝/不可变对象，与既有约定一致。OTEL 侧的真正过滤/聚合由宿主的 metrics backend 完成（指标属性即维度），本收集器只服务进程内管理与测试。

### 2.6 Traces 映射细则（`@agentix-e/nl2charts-otel`）

- **拓扑**：
  - 根 span：每个 `TraceEvent start` 创建 `SpanKind`（库调用为 `INTERNAL`，MCP server 工具可配置 `SERVER`），名称 `nl2charts.<surface>`（如 `nl2charts.ask`、`nl2charts.sql`、`nl2charts.mcp.ask_question`）；`TraceEvent end` 结束并设状态。
  - 阶段 span：`StageEvent start` 创建、`end` 结束；`parentSpanId` 为空时挂 root；有则挂对应阶段 span；名称 `nl2charts.stage.<stage>`；图谱/语义/图表同一规则。因事件带绝对时间戳，使用 `tracer.startSpan(name, { startTime: new Date(startMs) }, parentContext)`，结束 `span.end(new Date(endMs))`。
  - LLM span：`LlmCallEvent` 是单条完整记录，直接以 `startMs/endMs` 创建并结束 `CLIENT` span，名称 `nl2charts.llm.<purpose ?? 'call'>`，父上下文为 `event.spanId` 对应阶段 span。
  - transport span：`TransportEvent` 同样单条创建/结束；父节点通过 `TraceEvent/Root` 或关联的 `LlmCallEvent`？当前 `TransportEvent` 无 `parentSpanId`，**设计补充可选 `parentSpanId?: string`**，由 `createHttpProvider` 从 `LlmRequest.trace` 中携带的调用 span id 填入（没有则挂 root / 独立 trace），名 `nl2charts.transport`，`CLIENT`。
  - 校验事件：不新开 span，作为所属 span 的 `addEvent('validation', {...})`；失败同时计入 metrics/log。
  - 根 span 属性：`nl2charts.surface`、`nl2charts.trace.id`（内部同值）、`nl2charts.version`、宿主 `dimensions`（过滤后）、`error.type`（失败码）。
  - 状态：成功 `SpanStatusCode.OK`? OTEL 建议不显式设 OK 也可以；失败设 `ERROR` 并设 `error.type`/`nl2charts.error_code`，不把 SQL/结果写入 exception。
- **GenAI 与 HTTP 语义约定**：在单一 `semconv.ts` 中集中映射并固定版本，至少：
  - `gen_ai.system`（provider id）、`gen_ai.request.model`、`gen_ai.response.model`（若响应给出）、`gen_ai.operation.name`（如 `chat`）、`gen_ai.usage.input_tokens`、`gen_ai.usage.output_tokens`、`gen_ai.usage.cache_read.input_tokens`（缓存 prompt）、`gen_ai.response.finish_reasons`。
  - transport：`http.request.method`、`server.address`、`http.response.status_code`、`http.request.resend_count`、`error.type`。
  - 数据库 execute：`db.system`（由 engine id/dialect 映射，未知用 `nl2charts.engine`）、`db.operation.name`（可由 `attrs['nl2charts.path']`/SQL 首个动词提供，仅分类词）。
  - 所有 `nl2charts.*` 自定义属性保留；映射表作为数据导出 `OTEL_ATTRIBUTE_MAP`，测试逐项钉住。
- **采样**：库内不采样；尊重入站 `traceparent` 的 sampled 位；宿主 SDK sampler 决定是否记录。指标/日志不受 trace 采样影响。
- **冲突**：同一 `spanId` 的 start/end 乱序（理论上不会）、缺少 start 的 end（`TransportEvent`/`LlmCallEvent` 单条处理）、重复 end 均安全（幂等结束、记诊断计数）。

### 2.7 Logs 映射细则

- 事件源：`ValidationEvent` 失败→`validation.failed`（warn/error 取决于校验器：模型回复/SQL/图表不可渲染为 warn，宿主可映射）；`StageEvent` 错误→`stage.failed`；`LlmCallEvent`/`TransportEvent` 错误或重试→`llm.error`/`llm.retry`；`CallbackErrorEvent`→`callback.error`/`callback.timeout`；`TraceEvent` 中止→`trace.aborted`。
- 默认 `logLevel:'off'`（仅 `onLog` 存在时由适配包设置为 `'error'`）；`content:'none'` 时 `message` 为固定模板、`attributes` 只有枚举码/计数/耗时，不含问题、SQL、行、错误 message；`content:'redacted'` 时经 `redact(text)` 截断（`maxLogValueChars` 默认 512，可配）。
- OTEL 日志：优先使用注入的 `logger`；否则尝试可选 `@opentelemetry/api-logs` 的 `logs.getLogger(scope)`；若两者都不可用，仅通过宿主 `onLog`（若有）分发，不抛错。severity 映射 `debug→DEBUG(5)`, `info→INFO(9)`, `warn→WARN(13)`, `error→ERROR(17)`；日志上下文带 `traceId`/`spanId`，与 span 精确相关。
- 日志不记录完整 prompt/结果；需要审计内容的宿主应自行在回调/外部审计中处理，nl2charts 只提供结构化事件，避免日志管道成为数据外泄面。

### 2.8 结果校验事件与校验器词表（「返回结果校验失败次数」落地）

| `validator` | `target` | 触发点（文件） | `reason` 闭集示例 |
| --- | --- | --- | --- |
| `llm.reply_shape` | `llm_reply` | `ai/pipeline.ts` 读取回复/`extractSql`、空语句、截断 | `empty-reply`, `no-statement`, `truncated` |
| `llm.plan` | `llm_reply` | `ai/plan.ts` `parsePlan` 失败/空 | `unparseable`, `empty` |
| `llm.interpret` | `llm_reply` | `ai/interpret.ts` `parseInterpretation` | `empty`, `over-budget` |
| `llm.chart_choice` | `llm_reply` | `ai/choice.ts` `parseChartChoice` | `no-valid-option`, `unknown-option` |
| `llm.followup` | `llm_reply` | `ai/conversation.ts` `parseFollowUpResolution` | `unparseable`, `refused` |
| `sql.guard` | `sql` | `core/guard.ts`/`core/runner.ts` `inspectSql` 拒绝 | `unclassified-statement`, `write-statement`, `banned-function`, …（复用现有 `RejectReason`） |
| `semantic.query` | `semantic_query` | `core/semantic/model.ts` `buildContext`、`compile.ts`、`targets/assert.ts` 拒绝 | `unknown-metric`, `unknown-dimension`, `unsupported-target`, `join-path` |
| `semantic.model` | `semantic_model` | `studio/validate.ts` `validateModel` 的错误诊断（`severity:'error'` 才计 fail，warn 计 `ok=true` 附 issues） | `empty-model`, `duplicate-metric`, `alias-conflict`, `invalid-name`, `missing-expr`, `unknown-table` |
| `chart.ir` | `chart_ir` | `spec/ir.ts` `safeParseChartIR` / `openui/adapter.ts` 编译前 | `schema-invalid`, `lint-error` |
| `chart.renderable` | `chart_ir` | `openui/adapter.ts`：`renderable===false` 或 `NL2C_E_NOT_SUPPORTED`/`NL2C_E_EMPTY_RESULT` | `no-mark`, `empty-result`, `numeric-props` |
| `result.schema` | `result` | `spec/ir.ts` `ResultSchema` 校验入口；新增 `validateResult(input)` 纯函数返回 `{ok, issues}` 并在 `openui`/MCP/`runner` 输出边界可选上报 | `schema-invalid` |
| `tool.input` | `tool_input` | `mcp` 工具参数校验失败（JSON schema/必填项/会话冲突） | `invalid-argument`, `missing-schema`, `session-conflict` |

实现方式：
- 纯解析/校验函数保持纯：`const { ok, issues } = validateX(...)`；由**调用它们的表面**通过当前 `ObservationSpan`/`observer` 上报 `ValidationEvent`，同一次校验只上报一次（统一 helper `reportValidation(observer, input)`）。
- 失败是一次校验事件（`ok:false`）+ 指标 `nl2charts.validation.failures{validator,target,reason}` + 若有 span 则 `addEvent` + 可选日志；既有 `StageEvent` 错误继续保留（守卫拒绝仍会结束 `guard` 阶段为 error），两者语义不同：stage 失败表示流程中断/可修复，validation 表示「一个具体校验器对某个候选的判定」，不重复计数到 `stage.failures`。
- 纯同步表面（`compileChart`、`validateModel`、`validateResult`）新增可选 `observability?: Pick<ObservabilityOptions,'onEvent'|'onLog'|'dimensions'>` 或轻量 `ValidationReporter` 作为参数（`CompileChartRequest.observability` / `ValidateModelOptions.onValidation`），不传则零行为变化；有回调时生成单层 trace（`surface:'chart_compile'`/`'semantic_validate'`），使校验事件也有 traceId。
- 示例查询：
  - 「某租户结果校验失败次数」：`sum(nl2charts.validation.failures{app.tenant="acme"})`；
  - 「模型回复校验失败率」：失败 `validator=~"llm\\..*"` / 总 checks `outcome="fail"`；
  - 「图表不可渲染数」：`validator="chart.renderable"`。

### 2.9 `@agentix-e/nl2charts-otel` 包设计

**位置与依赖**：`packages/otel`，包名 `@agentix-e/nl2charts-otel`，版本与其它包同为 1.0.0（下一并发布版本由发布轮统一）；`dependencies: { "@agentix-e/nl2charts-spec": "workspace:*" }`；`peerDependencies: { "@opentelemetry/api": "^1.9.0", "@opentelemetry/api-logs": "^0.5x" }` 且均为 `peerDependenciesMeta.optional: true`（具体范围在实现轮锁定 lockfile 与预算）；零 Node 内建模块，浏览器可用。

**导出**：
```ts
export interface OtelTelemetryOptions {
  readonly tracer?: Tracer;                 // host-injected; default trace.getTracer(scope)
  readonly meter?: Meter;                   // host-injected; default metrics.getMeter(scope)
  readonly logger?: Logger;                 // host-injected OTEL logs Logger
  readonly scope?: { readonly name: string; readonly version?: string };
  readonly dimensions?: Dimensions;         // resource-level dimensions
  readonly metricDimensions?: readonly string[] | 'all'; // default 'all'
  readonly logs?: LogLevel | 'off';         // default 'error'
  readonly content?: 'none' | 'redacted' | 'full';
  readonly redact?: (text: string) => string;
  readonly maxLogValueChars?: number;       // default 512
  readonly histogramBuckets?: { readonly durationMs?: readonly number[]; readonly tokens?: readonly number[]; readonly rows?: readonly number[] };
  readonly spanKind?: Partial<Record<PipelineSurface, SpanKind>>; // default table
  readonly attributePrefix?: string;        // default 'nl2charts.'
}
export interface OtelTelemetry {
  /** Pass to any surface's observability option (and merge host onEvent/onFailure yourself if needed). */
  readonly observability: ObservabilityOptions;
  /** Delegates to injected providers only; never owns/shuts down host SDK. */
  readonly shutdown: () => Promise<void>;
}
export function createOtelTelemetry(options?: OtelTelemetryOptions): OtelTelemetry;
```

**行为要点**：
- 以事件中的 `traceId/spanId` 直接构造 `SpanContext`，通过 `trace.setSpanContext(context.background(), ...)` 与 `trace.wrapSpanContext`/`trace.setSpan` 建立父子关系，保证导出的 OTEL trace/span id 与内部/日志/微胶质 `taskId` 完全一致；不另起 root trace。
- `observability` 对象包含 `onEvent`、`onFailure`、`onLog`、`dimensions`、`traceContext` 等，宿主若还有自己的回调，可用导出的 `combineObservability(a, b)` 组合（顺序执行、逐个隔离）。
- 只使用 OTEL API，不引入 SDK、不设置全局 provider、不调用 `shutdown()` 宿主 provider；`shutdown()` 只 flush 适配器内部缓冲（如有）。宿主负责 `NodeSDK`/`MeterProvider`/`LoggerProvider`。
- 所有映射函数拆为纯函数（`spanDescriptorOf(event)`、`metricPointsOf(event)`、`logRecordOf(event)`），单测无需 SDK；集成测试用 devDependencies 中真实 `@opentelemetry/sdk-trace-base` + `@opentelemetry/sdk-metrics`（+ 可用时的 `@opentelemetry/sdk-logs`）与 `InMemorySpanExporter`/`PeriodicExportingMetricReader` 验证真实导出，不用手写假 SDK 断言。
- 预算：新包独立 bundle 预算（如 raw ≤ 25 KB、gzip ≤ 8 KB，以实现轮实测后钉住）；不改变现有 10 包预算。

**宿主用法示例**：
```ts
import { createOtelTelemetry } from '@agentix-e/nl2charts-otel';
import { createPipeline } from '@agentix-e/nl2charts-ai';

const telemetry = createOtelTelemetry({
  scope: { name: 'acme.analytics', version: '2.1.0' },
  dimensions: { 'app.tenant': tenantId },
  metricDimensions: ['app.tenant', 'app.route', 'app.surface'],
  logs: 'error',
});
const pipeline = createPipeline({ provider, observability: telemetry.observability });
const answer = await pipeline.ask({
  question,
  schema,
  dimensions: { 'app.route': '/ask', 'app.request_id': requestId }, // request_id in spans/logs, excluded from metrics by allowlist
  traceparent: incomingTraceparent,
});
```

### 2.10 兼容性、迁移与风险

- 事件联合新增分支：仓库内所有 `switch (event.kind)` 更新；外部消费者若穷尽 switch 需新增分支（写进 CHANGELOG/指南 81，按 minor 版本发布；由于 1.0.0 尚未 npm 发布，可在首次发布前吸收）。
- traceId/spanId 改为 W3C 格式：4 个既有测试断言更新；`AskResult.traceId`、`Microglia` taskId、日志相关字段全部自然统一；文档说明旧 `trace-` 仅存在于历史 readme/readings，不再产生。
- `onSpan`（runner 旧接口）保留、内部适配到新 observer/trace 事件并标记 deprecated；`onTraceStart` / `recallOnFailure` 保留并映射（见 3.7），不要求宿主重写。
- 默认关闭：不传 `observability`/`callbacks` 时零分配、零新事件；`createObserver` 的 noop 快路径继续存在并加 trace 事件 noop。
- 不写死：所有上限/默认值以导出常量 + 选项覆盖（`DEFAULT_DIMENSION_LIMITS`、`DEFAULT_HISTOGRAM_BUCKETS`、`DEFAULT_CALLBACK_TIMEOUT_MS` 等）；安全硬上限（如维度最多 64 键）仅作绝对兜底，正常配置受选项控制。

---

## 3. 问题二设计：处理管线关联节点的 Callback API

### 3.1 目标与非目标

**目标**：在管线每个关联节点提供类型化、可组合、可观测、可安全隔离的宿主回调；足以让宿主（含记忆/审计/自定义指标适配器）在**不修改产品包**的前提下跟随请求生命周期、获得所有上下文并只在明确允许的缝隙影响提示；同时绝不破坏「无配置即逐字节不变」与测量有效性。

**非目标**：
- 不提供任意中间件去改 SQL、守卫裁决、执行结果行、语义模型或编译器输出；
- 不把回调做成第二套事件系统（事件仍由同一 observer 发出，回调是同一执行点的另一个分发面）；
- 不承诺同步回调可等待异步工作；只有标注为 async 的干预缝隙可等待；
- 不引入 Node 专有 API（浏览器安全）。

### 3.2 两平面模型

| 平面 | 形态 | 执行 | 失败处理 | 能力 |
| --- | --- | --- | --- | --- |
| **观察平面** `observability` + `callbacks.observe` | 同步函数；事件/节点开始/结束/校验/失败/结果/生命周期 | 在事件发生点同步调用，不 await | 捕获并忽略（向外行为不变），转为 `CallbackErrorEvent` + 指标 + 日志 | 读上下文、写宿主自有状态（如打开 task / 记录 run / 指标 / 日志）；不能改结果 |
| **干预平面** `callbacks.intervene` | 仅两个 async 缝隙：`prompt.augment`、`repair.hint` | 在缝处 `await`，受可配置超时/AbortSignal 限制 | 超时/抛错/非法返回 → 当作空结果，记 `CallbackErrorEvent(timeout)`，提示保持字节不变 | 返回受约束的提示块；不接触 SQL/结果/模型 |

### 3.3 节点词表与载荷

`PipelineNode` 为闭集并随表面分组：

```ts
export const PIPELINE_NODES = [
  'request', 'validate', 'interpret', 'plan', 'prompt', 'generate',
  'guard', 'execute', 'diagnose', 'repair', 'rewrite', 'ground', 'audit', 'retry',
  'classify', 'render',
  'semantic.compile', 'semantic.lint',
  'chart.recommend', 'chart.lint', 'chart.render',
  'provider.call', 'tool.call', 'conversation.resolve',
] as const;
export type PipelineNode = (typeof PIPELINE_NODES)[number];
```

`PipelineNodePayloadMap`（只读、已脱敏/有界的载荷；不含完整 prompt/行数据）：

| 节点 | `start` 载荷 | `end` 载荷 |
| --- | --- | --- |
| `request` | `{ surface, question?, schemaDigest?, model? }`（question 仅回调可见，不进日志） | `{ status, attempts?, traceId }` |
| `validate` | `{ validator, target }` | `{ ok, reason?, issues? }` |
| `interpret` / `plan` / `prompt` | `{ attempt?, model? }` | `{ attempt?, ok, chars? }` |
| `generate` | `{ attempt, provider, model, promptChars }` | `{ attempt, sql?, shape?, truncated?, usage? }` |
| `repair` | `{ attempt, failureClass, errorCode? }` | `{ attempt, sql?, ok }` |
| `guard` | `{ attempt?, sqlChars }` | `{ ok, reason?, sql? }` |
| `execute` | `{ attempt?, engine, dialect }` | `{ ok, rowCount?, truncated?, durationMs }` |
| `ground` / `audit` / `rewrite` | `{ attempt? }` | `{ fired, changedCount? }` |
| `retry` | `{ attempt, reason }` | `{ willRetry: boolean }` |
| `provider.call` | `{ provider, model, purpose }` | `{ status, usage?, durationMs }` |
| `semantic.compile` | `{ target, metricCount? }` | `{ ok, statementChars? }` |
| `semantic.lint` | `{ metricCount }` | `{ errors, warnings }` |
| `chart.recommend` / `chart.lint` / `chart.render` | `{ rows, columns? }` | `{ mark?, renderable?, lintCount? }` |
| `tool.call` | `{ tool }` | `{ ok, errorCode? }` |
| `conversation.resolve` | `{ sessionId, hasQuery? }` | `{ resolvedBy, standaloneQuestion? }` |

### 3.4 TypeScript 契约（`spec` 纯类型 + 分发器）

```ts
export interface NodeHookContext<N extends PipelineNode = PipelineNode> {
  readonly node: N;
  readonly surface: PipelineSurface;
  readonly traceId: string;
  readonly spanId: string;
  readonly parentSpanId?: string;
  readonly attempt?: number;
  readonly startedAt: number;
  readonly dimensions: Dimensions;
  readonly payload: PipelineNodePayloadMap[N];
  readonly signal?: AbortSignal;
}
export interface NodeHookEndContext<N extends PipelineNode = PipelineNode> extends NodeHookContext<N> {
  readonly endedAt: number;
  readonly durationMs: number;
  readonly status: 'ok' | 'error' | 'skipped';
  readonly errorCode?: ErrorCode;
  readonly failureClass?: FailureClass;
}

export type NodeObserver<N extends PipelineNode = PipelineNode> = (ctx: NodeHookContext<N>, phase: 'start' | 'end') => void;
export type NodeCallbacks = { readonly [N in PipelineNode]?: readonly NodeObserver<N>[] };

export interface PromptBlock {
  readonly heading: string;                 // e.g. 'Recalled knowledge:'
  readonly text: string;                    // rendered data, quoted/escaped by existing recall renderer
  readonly placement?: 'before-question' | 'after-diagnostics' | 'repair';
}
export interface PromptAugment { readonly blocks: readonly PromptBlock[]; readonly source?: string }
export interface RepairHint { readonly block: PromptBlock; readonly source?: string }

export interface PromptInterceptContext {
  readonly surface: PipelineSurface;
  readonly traceId: string;
  readonly question: string;
  readonly schemaDigest?: string;
  readonly attempt: number;
  readonly phase: 'generate' | 'repair';
  readonly failureClass?: FailureClass;
  readonly errorCode?: ErrorCode;
  readonly diagnosis?: string;
  readonly dimensions: Dimensions;
  readonly signal?: AbortSignal;
}

export interface PipelineCallbacks {
  readonly trace?: {
    readonly start?: (ctx: TraceCallbackContext) => void;
    readonly end?: (ctx: TraceEndCallbackContext) => void;
  };
  readonly observe?: {
    readonly node?: NodeCallbacks;
    readonly validation?: (event: ValidationEvent) => void;
    readonly result?: (ctx: ResultCallbackContext) => void;   // once, after success result is final
    readonly error?: (ctx: ErrorCallbackContext) => void;    // once, terminal failure/refusal
    readonly callbackError?: (event: CallbackErrorEvent) => void;
  };
  readonly prompt?: {
    readonly augment?: (ctx: PromptInterceptContext) => PromptAugment | undefined | Promise<PromptAugment | undefined>;
  };
  readonly repair?: {
    readonly hint?: (ctx: PromptInterceptContext) => RepairHint | string | undefined | Promise<RepairHint | string | undefined>;
  };
  /** Default timeout for async interceptors; 0 = no library timeout; default 2000ms. */
  readonly timeoutMs?: number;
  /** If true, invalid PromptAugment/RepairHint shapes are rejected and treated as empty. Default true. */
  readonly validateResults?: boolean;
}
```

分发器（`spec` 导出，供各面包线复用，避免每个表面各写一套）：

```ts
export interface CallbackRuntimeOptions {
  readonly callbacks?: PipelineCallbacks;
  readonly observability?: ObservabilityOptions;
  readonly dimensions?: Dimensions;
  readonly traceContext?: TraceContext;
  readonly idGenerator?: TraceIdGenerator;
  readonly clock?: () => number; // injection for tests; default Date.now
}
export function createCallbackRuntime(options: CallbackRuntimeOptions): CallbackRuntime;
export interface CallbackRuntime {
  readonly traceId: string;                 // '' when nothing is installed
  readonly enabled: boolean;
  readonly observer: Observer;              // noop when disabled
  readonly startTrace: (surface: PipelineSurface, attrs?: EventAttrs) => TraceScope;
  readonly startNode: <N extends PipelineNode>(node: N, payload: PipelineNodePayloadMap[N], opts?: { attempt?: number }) => NodeScope<N>;
  readonly validation: (input: Omit<ValidationEvent, 'kind' | 'traceId' | 'spanId' | 'parentSpanId' | 'dimensions'>) => void;
  readonly runPromptAugment: (ctx: PromptInterceptContext) => Promise<PromptAugment | undefined>;
  readonly runRepairHint: (ctx: PromptInterceptContext) => Promise<string | undefined>; // renders blocks via existing recall renderer
  readonly finishTrace: (scope: TraceScope, result: TraceEndInput) => void;
}
```

### 3.5 执行语义（必须逐条实现并测试）

1. **顺序**：同一节点多个回调按注册数组顺序执行；旧选项（`onTraceStart`、`recallOnFailure`）视为注册表中靠前的条目（先旧后新），结果按顺序合并。
2. **配对**：每个 `start` 必发唯一 `end`（`ok/error/skipped`）；异常路径通过 `try/finally` 保证；`finishTrace` 必在结果/错误/中止时调用一次；回调自身异常也走结束语义（`status:'error'` 记录在事件中，但不会改变业务失败类别）。
3. **零分配快路径**：`observability` 与 `callbacks` 都未配置时，`createCallbackRuntime` 返回共享 `NOOP`，`traceId === ''`，`AskResult.traceId` 不出现；提示/结果逐字节与旧版一致。
4. **traceId 可见性**：任一 `observability.onEvent/onFailure/onLog` 或 `callbacks` 存在时分配 W3C trace（并接受入站 `traceparent`）；`AskResult.traceId` 此时存在，宿主可继续用 `bridge.record(traceId,...)` 或改由 `observe.result/finish` 归档。
5. **隔离**：所有回调异常/非法返回值被捕获；转换为 `CallbackErrorEvent` 发给 `observability.onEvent`（若有）、指标 `nl2charts.callback.errors`、日志；不向调用者抛出，不改变 SQL/结果/错误码。回调抛错的 `end` 仍以业务真实状态结束（不让回调异常伪造失败）。
6. **超时与取消**：仅 async 干预（`prompt.augment`、`repair.hint`）受 `timeoutMs` 控制（默认 2000ms；0 关闭）；使用 `AbortSignal` 与内部 `setTimeout` 竞速，超时后忽略迟到结果并发出 `CallbackErrorEvent{timeout:true}`；若调用方 `signal` 已中止，跳过回调立即按中止路径处理。同步观察回调无超时（它们必须快速）；慢回调的耗时会计入 `nl2charts.callback.duration`（异步）与节点事件 duration，宿主可监控。
7. **只读上下文**：传给回调的 `payload`/`dimensions`/上下文对象不可变（`Object.freeze` 于开发模式或文档保证只读类型）；回调不能通过引用修改内部状态。
8. **提示字节稳定**：`PromptAugment` 空 blocks 或 `RepairHint` 空文本/空白 → 完全不渲染标题、不改提示字节；非空块复用现有 `renderRecallText`/`PromptOptions.knowledge` 的引用式渲染（标题+原文、转义、预算截断由调用链负责）；同一输入相同块产生相同字节。
9. **顺序与并发**：同一请求节点严格串行，不同请求并发互不阻塞；`traceId` 作为键；宿主适配器如需串行化自身存储，自行在回调内排队（如现有 microglia bridge 的 per-trace 队列）。
10. **重入**：回调内同步调用其他 nl2charts 纯函数（如 `schemaDigest`）安全；若回调再次驱动另一个 `ask()`，产生独立 trace，不递归复用当前 runtime。
11. **内容边界**：回调上下文不含完整 prompt、完整行数据或密钥；`generate.end` 仅给候选 `sql`/`shape`/`usage`（宿主需要原文可自行在 adapter 侧记录）；`request.start` 给 `question`（宿主本就有）以便记忆 recall/scope 计算；这些字段不进入默认遥测负载。
12. **维度**：`PipelineCallbacks` 本身不另带 dimensions；请求级维度来自 `ObservabilityOptions.dimensions` + 单次请求 `dimensions`，回调上下文读到合并后的 `dimensions`（所以即使只配置 callbacks 也可传请求 `dimensions`，需在请求类型上提供）。

### 3.6 各表面接线矩阵

| 表面 | 选项（新增/透传） | 节点覆盖 | 备注 |
| --- | --- | --- | --- |
| `createRunner` (`packages/core`) | `RunnerConfig.callbacks?`；`SqlOptions.dimensions?`/`traceparent?` | `request`(sql/stream), `guard`, `execute`, `render`?（stream 结束） | `onSpan` 保留；runner 的 trace 事件覆盖 sql 与 stream |
| `createPipeline` (`packages/ai`) | `PipelineOptions.callbacks?`；`AskRequest.dimensions?`/`traceparent?` | `request`, `prompt`, `interpret`, `plan`, `generate`, `guard`, `execute`, `repair`, `rewrite`, `ground`, `audit`, `retry`, `diagnose` | 现有 `onTraceStart`/`recallOnFailure` 映射；`PromptOptions.knowledge` 保持 |
| `createConversation` (`packages/ai`) | `ConversationOptions.callbacks?`；`ConversationAskRequest.dimensions?` | `conversation.resolve` + 内部 pipeline 节点 | `dialogueContext`/`resolver` 保持不变 |
| `createGraphAsk` (`packages/ai`) | `GraphAskOptions.callbacks?`；请求 `dimensions?` | `validate`, `plan`, `generate`(via 子生成器), `execute`, `rewrite`, `classify`, `render`, `retry` | 嵌套 `plan`/`execute` 带 parentSpanId |
| `createGraphLlmGenerator` (`packages/ai`) | `GraphLlmOptions.callbacks?` | `generate`, `repair`, `rewrite` | |
| `createHttpProvider` (`packages/ai`) | `HttpProviderOptions.callbacks?`；`LlmRequest.trace` 传播 | `provider.call` | transport 事件增加 `parentSpanId`；注入 `traceparent` |
| `createPipeline` 内部的 `prompt.augment`/`repair.hint` | 见上 | 生成前/修复前 | 空结果字节不变 |
| `compileQuery` 包装（`packages/core/semantic`） | 纯函数保持；新增 `compileQueryObserved(query, model, options, observability?)` 或 `CompileOptions.observability?` | `semantic.compile` | 不改 `compileQuery` 默认签名行为；`CompileSqlOptions` 增加可选 `observability` 字段即可（纯函数、无模型调用） |
| `validateModel` (`packages/studio`) | `ValidateModelOptions?{observability?}`（第二参数可选） | `semantic.lint`, `validate` | 保持 `validateModel(model)` 原调用兼容 |
| `compileChart` (`packages/openui`) | `CompileChartRequest.observability?` / `callbacks?`（仅 `observe`，因同步） | `chart.recommend`, `chart.lint`, `chart.render`, `validate` | 同步回调仍同步；async 干预不适用于同步表面 |
| `mcp` 工具（`packages/mcp`） | `AskOptions.callbacks?`、`GraphToolOptions.callbacks?`、server `SemanticContext` 透传；`tool.call` 节点 | `tool.call` + 内部表面节点 | 工具参数由宿主/服务端配置注入维度，不信任客户端任意 tags |
| `validateResult` (`spec`) | `ValidateResultOptions?{observability?}`；`Runner` 输出处可选上报 | `result.schema` | 默认调用不产生事件 |

**实现纪律**：所有表面通过 `createCallbackRuntime` + `startNode` 包装，不各自造回调循环；节点 payload 在唯一 mapper 里构造并裁剪，避免各表面载荷不一致。

### 3.7 兼容映射与示例

- `PipelineOptions.onTraceStart` ≈ `callbacks.trace.start` 的旧形态（sync）；二者都存在时二者都调用（旧先、新后）。
- `PipelineOptions.recallOnFailure` ≈ `callbacks.repair.hint` 的旧形态（返回 string）；二者都存在时都调用，按顺序取非空块拼接；空/未配置/异常时修复提示逐字节不变。
- `PromptOptions.knowledge` 保持为静态块；不通过回调改名或移动。
- 结果回调：`callbacks.observe.result` 在最终答案已确定、即将返回前同步调用（含 `traceId`、`sql`/`result` 摘要、维度），供微胶质归档或审计；宿主仍可继续使用 `AskResult.traceId` + 自己的 `record`。
- 示例（宿主侧，不依赖 microglia，仅展示契约）：
```ts
const callbacks: PipelineCallbacks = {
  trace: { start: (ctx) => openTask(ctx.traceId, ctx.question) },
  observe: {
    node: {
      generate: [(ctx, phase) => { if (phase === 'end') logGeneration(ctx) }],
    },
    validation: (event) => { if (!event.ok) counters.validationFailed(event.validator) },
    result: (ctx) => archiveAccepted(ctx.traceId, ctx.sql),
    callbackError: (event) => metrics.increment('host.callback_error', { hook: event.hook }),
  },
  repair: { hint: async (ctx) => recallHintFor(ctx.failureClass) },
};
const pipeline = createPipeline({ provider, callbacks });
```

---

## 4. 问题三设计：microglia 研究与宿主侧集成

### 4.1 定位与能力矩阵

microglia 是**记忆/反馈放大器库**，不是 NL2SQL 引擎、不是 UI、不是网络服务、不是语义层；它把宿主收集到的修正/结果转成带作用域的规则并在后续请求召回。它不修改宿主结果，也不持有宿主数据模型。其与 nl2charts 的关系是「宿主侧可选装配」而非「产品依赖」。

| nl2charts 通用能力（新增/已有） | microglia 动作 | 是否产品依赖 |
| --- | --- | --- |
| `callbacks.trace.start/end` + W3C `traceId` | `openTask({taskId: traceId, taskType, sessionId?})` / `task.complete(status)` | 否 |
| `callbacks.observe.node`（`generate`/`repair` start/end）+ `attempt` | `task.begin({attempt, input:{question, schemaDigest}, ...})`；失败完成 run + `run.outcome(false, failureClass, stage:code)` | 否 |
| `callbacks.observe.result` 或 `AskResult.traceId` | `run.complete(output)`；之后宿主调用 `run.edit/rate/clarify/abstain/outcome` 归档用户反馈 | 否 |
| `callbacks.observe.validation` | 宿主可选择把校验失败映射成 `run.outcome(false, validatorReason)` 或存为反馈；是否写入由宿主决定（避免自动标签噪声） | 否 |
| `callbacks.repair.hint`（保留 `recallOnFailure`） | 失败后在修复回合前 `recall({task,text,scope:{..., reasonCode: failureClass}})`；空 pack → `undefined`，提示字节不变 | 否 |
| `callbacks.prompt.augment` | 若宿主显式开启「生成前召回」（默认不推荐，实测 −3.7pp），返回 `PromptBlock`；关闭即无字节变化 | 否 |
| `dimensions` | 宿主映射部分低基数键（如 `app.tenant`）到 microglia 的 `namespace`/`scope`；**不是全量自动透传**，宿主显式映射，避免高基数/PII 进入记忆键 | 否 |
| `PromptOptions.knowledge` | 宿主已有静态 pack 的注入点，保持不变 | 否 |
| 语义模型/编译/图表 API | 宿主把用户修正后的模型/查询作为反馈或显式编辑（经 `validateModel`/`compileQuery` 校验），microglia 不直接改模型 | 否 |

### 4.2 明确不做的事（安全与测量有效性）

1. **产品包不导入 microglia**，不导出 `MicrogliaHost` 类型，不出现 `microglia` 命名；适配器只在 `test/fixtures/microglia/` 与宿主仓库。
2. **记忆只能影响提示文本**：召回块作为引用数据块注入；不得改写 SQL、跳过守卫、改语义模型或结果；任何模型变更必须经 `studio/validate` / `compileQuery` 显式校验并由宿主/用户发起。
3. **空召回逐字节缺省**：召回为空/空白/抛错/超时一律等同未配置；这是历史读数可复用的前提。
4. **不把 microglia SQL 适配器当正确性 oracle**：其 `/sql` 是测量侧工具，产品的守卫/执行/校验链保持自有实现。
5. **不直接透传全部遥测维度/内容**：microglia 的 `namespace`、`scope` 由宿主显式构造；问题文本只在召回需要时传入；不写 prompt/结果到通用日志。
6. **不复开已关闭的付费准确率臂**：现有证据不足，任何新 seam 先做零调用天花板，再预注册付费臂（上限沿用路线图规则，如 ≤¥10/臂），且需预注册批准。

### 4.3 适配器结构与一致性测试

- **位置**：`test/fixtures/microglia/` 扩展：
  - `bridge.ts`：现有结构型 `MicrogliaHost`（`recall`/`openTask` + run/task 结构方法）扩展使用 `callbacks`：`trace.start` → openTask；`observe.node` generate/repair → begin/complete/outcome；`observe.result` → complete + accepted；保留 `record/edit/rate/clarify/abstain/outcome` 显式方法。
  - `recall.ts`：`RecallSource` 两缝隙保持；新增 `callbacks.repair.hint` 适配（包装现有 recall），以及可选的 `prompt.augment`（默认关闭）。
  - 结构类型只声明适配器实际调用的成员，不 import `@agentix-e/microglia` 的类型；兼容测试在 CI 中针对固定 microglia commit/tag（从现有 pin 更新到 1.0.0 对应提交，并记录 hash）构建真实包运行。
- **一致性测试**（全部零模型调用，真实 microglia 包 + 真实 SQLite/临时目录）：
  1. trace→task、attempt→run、失败 outcome、accepted 归档、反馈先 complete 后反馈的规则；
  2. 回调缺失/空召回/抛错/超时四类情况下提示与结果逐字节相同；
  3. 同一 trace 并发回调顺序与 per-trace 串行化；
  4. `dimensions` 只经显式映射进入 scope，不自动携带请求 id/问题文本；
  5. 校验失败映射为显式可选行为（默认不写反馈）；
  6. 产品包导入禁令（现有 `check-layering`/exports 门禁 + 新增 import 扫描断言）继续通过；
  7. 兼容测试对未发布包走源码链接路径（与现有 CI 一致），发布后切 registry 版本不改适配器代码。

### 4.4 零调用决策记录

- 现状已有 `nl2charts` 侧微胶质读数均无正收益或低于杆；microglia-docs 自身记录 nl2charts 场景预算消耗 ¥44.0236、无新付费候选；本轮新增能力是**可观测性与通用回调基础设施**，不改变模型提示（默认无 prompt 改动），因此**不设定任何新的付费臂**。
- 若未来宿主需要验证「回调驱动的反馈捕获 + 召回」准确率：先做零调用天花板（在冻结失败集上统计可触达题数），低于预注册净胜杆即书面关闭；过杆才按既有预注册流程申请预算；默认不自动开启召回。

---

## 5. 子包布局、依赖分层与文件清单

### 5.1 包布局（11 个可发布包，新增 `packages/otel`）

```
packages/
  spec/     @agentix-e/nl2charts-spec     contracts: IR, errors, config, recall, observability v2, callbacks v1
  core/     @agentix-e/nl2charts-core     runner, guard, semantic compile (observability optional)
  ai/       @agentix-e/nl2charts-ai       pipeline, graph, conversation, provider, embeddings
  chart/    @agentix-e/nl2charts-chart    recommendation/lint rendering
  openui/   @agentix-e/nl2charts-openui   chart compile/host adapter
  studio/   @agentix-e/nl2charts-studio   model validation/editor
  mcp/      @agentix-e/nl2charts-mcp      MCP server/tools
  node/     @agentix-e/nl2charts-node     node engines, caches, CLI binding helpers
  cli/      @agentix-e/nl2charts-cli      CLI
  devkit/   @agentix-e/nl2charts-devkit  eval/stats helpers
  otel/     @agentix-e/nl2charts-otel    NEW: OTEL metrics/traces/logs adapter (peer deps only)
```

依赖方向：`spec`（零外部运行时依赖）→ `core` / `ai` / `chart` / `openui` / `studio` / `mcp` / `cli` / `node` / `devkit` →（无反向）；`otel → spec + optional peer @opentelemetry/api(-logs)`；**任何发布包都不得依赖 `otel` 或 microglia/cortex**。`pnpm-workspace` 自动覆盖 `packages/*`；`check-layering`/`check-exports`/`gate:npm-publish`/`gate:budgets`/`gate:doc-inventory` 在 R475–R476 更新为 11 包，不得跳过。

### 5.2 预计新增/修改文件

| 轮次 | 包 | 文件（不穷尽测试） |
| --- | --- | --- |
| R470 | `spec` | `src/observability.ts`（扩展）、新增 `src/telemetry.ts`（Dimensions/trace context/validation/callback error/LogRecord/limits/merger）、`src/trace.ts`（W3C 解析/生成/ID）、`src/index.ts` 导出 |
| R471 | `spec` | 新增 `src/callbacks.ts`（节点词表、payload map、PipelineCallbacks、CallbackRuntime、分发器/超时/隔离） |
| R472A | `core`/`ai` | `runner.ts`、`pipeline.ts`、`graph-ask.ts`、`graph-llm.ts`、`observe.ts`、`provider.ts`、`conversation.ts`、`plan.ts`/`interpret.ts`/`choice.ts`（增加 validation 上报入口/options） |
| R472B | `openui`/`chart`/`studio`/`mcp` | `openui/src/adapter.ts`、`studio/src/validate.ts`、`mcp/src/{ask,graph-tools,semantic}.ts`、`chart` 相关编译入口（如需要） |
| R473 | `otel`（新） | `package.json`、`src/index.ts`、`src/{trace,metrics,logs,semconv,combine}.ts`、测试、README；根 `package.json`/CI gate 相应配置视检查脚本需要 |
| R474 | `test/fixtures/microglia` | `bridge.ts`、`recall.ts`、`connector.test.ts`、`recall.test.ts`；`ci.yml`/`quality` pin 更新（如适用）；新增回调一致性测试 |
| R475 | 文档 | `docs/guide/81-observability-otel-and-dimensions.md`、`docs/guide/82-pipeline-node-callbacks.md`（英文，新建）、更新 `77..`/`78..`/`CHANGELOG.md`/`README` 相关包/`docs/design/`（外部设计）；`nl2charts-docs` 中文同步与 `readings/` |
| R476 | 全仓 | 门禁校验、覆盖账本、发布就绪审计 JSON、CHANGELOG 发布条目；无产品行为变更 |

### 5.3 新包/导出契约检查

- `spec/src/index.ts` 新导出：`DEFAULT_DIMENSION_LIMITS`、`sanitizeDimensions`、`mergeDimensions`、`dimensionKey`、`parseTraceparent`、`formatTraceparent`、`createTraceIds`、`validateResult`、`PIPELINE_NODES`、`createCallbackRuntime`、相关类型。
- `otel` 新导出：`createOtelTelemetry`、`combineObservability`、`OTEL_ATTRIBUTE_MAP`、`DEFAULT_HISTOGRAM_BUCKETS`、类型（`OtelTelemetryOptions` 等）。
- 既有导出不删除；`onSpan` 保留（deprecated）；`gate:exports` 基线在 R475 更新并在 R476 核对 API 符号数。

---

## 6. 实施计划：R470–R476（步骤、并行、轮次、时间、成本）

### 6.1 总览

| 轮次 | 主题 | 依赖 | 并行轨道 | 预计墙钟 | 成本（CNY） | 核心验收 |
| --- | --- | --- | --- | ---: | ---: | --- |
| **R470** | 可观测性契约 v2（`spec`）：W3C trace/span、trace/validation/callback 事件、dimensions、log 契约、指标收集器分组 | 无 | 仅此一件（与 R471 同包，串行） | 2.0 h | **¥0** | 新纯函数 100% 分支覆盖；旧事件/旧 `onSpan` 兼容测试；`tsc` 绿 |
| **R471** | 管线节点回调契约（`spec`）：节点词表、payload map、`PipelineCallbacks`、`createCallbackRuntime`、超时/隔离/排序/不可变测试 | R470 | 仅此一件（`spec`） | 1.5 h | **¥0** | 回调缺席逐字节不变；异常/超时隔离；并发/顺序/重入测试；四维 ≥95% |
| **R472** | 表面接线 A：`core`/`ai`（runner、pipeline、graph、provider、conversation、LLM 解析校验）；**并行** 表面接线 B：`openui`/`chart`/`studio`/`mcp`（同步校验/渲染/工具节点） | R470+R471 | **A ∥ B**（文件所有权分离，互不碰同一包） | 1.5 h（两条并行，合计 3.0 h 工作量） | **¥0** | 所有表面旧调用零行为变化；维度从配置/请求传播；W3C traceparent 进出；校验事件逐器触发；回调即可驱动无模型测试 |
| **R473** | `@agentix-e/nl2charts-otel` 新包：事件→OTEL traces/metrics/logs 映射、semconv、合并器、真实 SDK 测试 | R470（类型）；可与 R472 并行 | **R473 ∥ R472**（新包独立目录） | 2.0 h | **¥0** | 真实 `@opentelemetry/sdk-*` 导出断言；id 与内部一致；采样/无 SDK 降级；预算门禁；四维 ≥95% |
| **R474** | microglia 宿主侧适配夹具扩展与一致性测试（结构类型、pin 更新、零调用）；不触碰产品包 | R471（类型）+ R472A（接线） | 可与 R473 后段并列（仅改 `test/fixtures/microglia`） | 1.5 h | **¥0** | 产品包 0 import；夹具结构兼容；空召回/异常/超时逐字节；真实 microglia 包测试；无付费调用 |
| **R475** | 英文外部文档/指南 81–82/包 README/CHANGELOG/设计文档更新；中文 `nl2charts-docs` 同步；发布元数据 11 包 | R472–R474 | **A（nl2charts 文档与元数据）∥ B（docs 仓同步）** | 1.5 h | **¥0** | `check-doc-inventory` 11 包；`check-commands`；指南示例编译；文档无密钥 |
| **R476** | 总门禁 + 发布就绪复核（11 tarball、PUB1–PUB11、全量测试/覆盖/工作流/两仓 CI Pages） | R475 | 单线（验证类） | 1.0 h | **¥0** | 全部 gate 绿；`readings/476/publish-readiness-476.json`；`ready-to-publish`（npm/tag 留业主） |
| **合计** | 7 轮 | — | 最大并行度 3 轨（R472A ∥ R472B ∥ R473） | **约 9.5 h 墙钟**（串行工作量约 11.5 h） | **¥0** | 0 模型调用、0 付费评测 |

> 时间说明：上表按单轮 1.5–2.0 h 估算，含 TDD 测试、类型检查、覆盖率补齐、文档与提交等待；不含 GitHub Actions 排队/长测等待（依据历史经验约 +0.3–0.8 h，可与下一轮只读准备重叠）。**成本**：全部实现、测试、门禁、文档均为零模型调用零数据库付费调用；测试内使用真实 SQLite/临时文件/内存 OTEL SDK，不产生外部 API 费用。**无付费准确率评测臂**（§4.4）。若复用同一执行器（单智能体）顺序执行，墙钟约 11.5 h；有多轨执行器时按上表并行。

### 6.2 每轮任务清单（10+ 项，TDD 先行）

**R470（spec 遥测契约）**
1. 先写失败测试：`packages/spec/test/telemetry.test.ts`（dimensions 规范化/合并/保留前缀/边界/超限丢弃）、`trace.test.ts`（traceparent 解析/生成/非法输入/ID 格式）、`observability-v2.test.ts`（trace/validation/callback 事件、`createObserver` 维度传递、`MetricsCollector` 新指标与 `dimensionKeys` 分组/溢出/重置）。
2. 定义 `Dimensions`、`DimensionPolicy`/限额默认与绝对上限、`sanitizeDimensions`/`mergeDimensions`/`dimensionKey`。
3. 定义 W3C `TraceContext`/`TraceIdGenerator`、`parseTraceparent`/`formatTraceparent`；替换内部 `trace-` 生成器（更新 4 处旧测试断言与文档）。
4. 扩展事件联合：`TraceEvent`、`ValidationEvent`、`CallbackErrorEvent`；为 stage/llm/transport/failure 加 `dimensions`；为 `TransportEvent` 加 `parentSpanId?`。
5. 扩展 `ObservabilityOptions`（`onLog`、`dimensions`、`traceContext`、`logLevel`、`content`、`idGenerator`、`limits`），定义 `LogRecord`/`LogEventCode`。
6. 扩展 `MetricsCollector`：validation/callback 指标、`dimensionKeys`/`maxGroups` 分组、`overflowEvents`、`reset()` 清空分组；保持旧字段形状。
7. 实现 `validateResult` 纯函数（`ResultSchema` 包装）与测试。
8. 更新 `spec` 导出与所有包内 `ObservabilityEvent` 穷尽 switch 编译（必要时先最小适配，R472 完成表面）。
9. 跑 `npx vitest run packages/spec/test --coverage`，补充分支至 ≥95%（目标 100% lines/statements/functions）。
10. `npx tsc -p tsconfig.json --noEmit`；`node tools/check-exports.mjs`（视脚本）与 `check-commands` 预检。
11. 记录 `DEFAULT_*` 常量（限额、桶边界、日志上限）与注释（英文），避免魔法数字。
12. 提交英文 commit（Lambertyan），推送前本地 gate 绿。

**R471（spec 回调契约）**
1. 先写失败测试：`callbacks.test.ts`（节点 start/end 配对、payload 类型、顺序、旧钩子先于新钩子、同步异常隔离并产出 `CallbackErrorEvent`、`timeoutMs` 超时、`AbortSignal` 中止、空结果字符串/对象、非法 `PromptAugment` 拒绝、`validateResults`、并发 trace 独立、重入安全、`traceId==''` 快路径）。
2. 定义 `PIPELINE_NODES`、`PipelineNodePayloadMap`、`NodeObserver`、`PipelineCallbacks`、`PromptBlock`/`PromptAugment`/`RepairHint`、`PromptInterceptContext`、回调上下文/生命周期类型。
3. 实现 `createCallbackRuntime`：noop 快路径、追踪作用域、节点作用域（try/finally 保证 end 一次）、验证事件上报、`runPromptAugment`/`runRepairHint` 超时竞速与隔离、`finishTrace` 幂等、`CallbackErrorEvent` 分发与计数。
4. 实现提示渲染辅助（复用既有引用块渲染规则，不新增 prompt 文案；空白块=空）。
5. 确保 `ObservabilityOptions` 与 `callbacks` 同时/单独工作时事件与 traceId 分配规则一致。
6. `spec` 导出新符号；更新包 README/API 文档注释（英文）。
7. 覆盖率四维 ≥95%；`tsc`；无外部依赖、浏览器安全（`globalThis`/`setTimeout`/`AbortController` 均标准 API）。
8. 记录所有默认值（`DEFAULT_CALLBACK_TIMEOUT_MS=2000`、`maxIssues=10` 等）为导出常量并可覆盖。
9. 添加对 `createCallbackRuntime` 性能快路径的微基准/分配断言（可选但建议：禁用时返回单例）。
10. 提交并说明与 R470 的合成契约。

**R472（表面接线 A+B，双轨并行）**
1. A 轨（core/ai/provider）：`RunnerConfig`/`SqlOptions` 接 `callbacks`/dimensions/traceparent；runner 发 `TraceEvent` 与 `request`/`guard`/`execute` 节点；保留 `onSpan`。
2. A 轨：`pipeline.ts` 接 `callbacks`/请求维度/traceparent；`onTraceStart`/`recallOnFailure` 映射进 runtime；阶段节点（prompt/interpret/plan/generate/guard/execute/repair/rewrite/ground/audit/retry）与 payload 统一经 runtime；`prompt.augment`/`repair.hint` 接入生成与修复回合，空结果字节断言。
3. A 轨：回复解析校验事件（`readStatement` 形状、`parsePlan`、`parseInterpretation`、`parseChartChoice`、`parseFollowUpResolution`）；sql guard 拒绝的 `ValidationEvent`；`AskResult.traceId` 规则；conversation 节点。
4. A 轨：`graph-ask`/`graph-llm` 接 `callbacks`/节点/校验/维度；嵌套 parentSpanId 保持。
5. A 轨：`provider.ts` 接 `LlmRequest.trace` 注入 `traceparent`/`tracestate`；transport 事件带 `spanId`/`parentSpanId`；`provider.call` 节点；重试/错误仍走既有逻辑；`onSpan`/旧测试零回归。
6. B 轨（openui/chart/studio/mcp）：`compileChart`/`recommend` 接可选 observability/同步 observe 回调，上报 `chart.recommend`/`chart.lint`/`chart.render` 与 `ValidationEvent`（`chart.ir`/`chart.renderable`）；不可渲染异常仍原样抛出。
7. B 轨：`studio.validateModel` 增加可选 options（兼容旧签名），上报 `semantic.lint` / `ValidationEvent{semantic.model}`（错误/警告）。
8. B 轨：`core/semantic` 的 `compileQuery`/`assertTargetSupports`/`buildContext` 拒绝路径可选上报 `semantic.compile` 与 `validation{semantic.query}`（保持纯函数默认行为）。
9. B 轨：`mcp` 工具透传 callbacks/observability/直接配置维度；`tool.call` 节点；`tool.input` 校验事件；stdio session 保持。
10. 跨轨验证：各表面不带新选项时全量旧测试绿且输出/提示逐字节不变（对关键路径做快照/黄金字节断言）；带回调时节点事件完整、无模型调用测试全部可跑。
11. 新测试覆盖：runner/pipeline/graph/provider/openui/studio/mcp 各自的新增分支；四维覆盖 ≥95%。
12. `tsc`、受影响包测试、`check-commands` 预检；提交英文 commit。

**R473（OTEL 适配包）**
1. 先建 `packages/otel`，写失败测试（映射纯函数 + 真实 SDK 导出测试）。
2. `package.json` 版本 1.0.0、public、repository/PUB11 字段、exports、peerDependencies（`@opentelemetry/api` 必需 peer、`@opentelemetry/api-logs` 可选 peer）、devDependencies 含真实 SDK 测试依赖（不发布）。
3. 实现 `createOtelTelemetry`：trace/span 生命周期映射（root/stage/llm/transport）、W3C SpanContext 同步、属性映射（semconv + `nl2charts.*` + dimensions）、错误状态（无内容泄漏）。
4. 实现 metrics 映射：上表全部指标/直方图桶可配；`metricDimensions` 允许列表；`UpDownCounter` 活跃请求；counter/histogram 幂等处理。
5. 实现 logs 映射：`onLog`/`logLevel`/`content`/`redact`/`maxLogValueChars`；logger 注入优先，`@opentelemetry/api-logs` 可选加载，缺失降级不抛错；severity 映射。
6. 实现 `combineObservability`（顺序、隔离、异常计数）与 `shutdown`（仅适配器内部，不关宿主 SDK）。
7. 导出 `OTEL_ATTRIBUTE_MAP`、`DEFAULT_HISTOGRAM_BUCKETS`、类型与 memory-leak 防护（已完成 span 的映射表清理；trace 结束清理 root/span 表，测试验证不累积）。
8. 测试：真实 `SimpleSpanProcessor + InMemorySpanExporter` 验证 trace id/span id 父子、状态、属性；真实 `MeterProvider + PeriodicExportingMetricReader/InMemoryMetricExporter` 验证 counters/histograms 与维度过滤；日志用真实 Logger 实现/可选 SDK；无 SDK/无 logger 降级；采样关闭时 span 丢失但 metrics 仍计。
9. 预算：新增 bundle 预算入口（修改 `tools/check-budgets` 或对应配置，视现有实现）；跑预算门禁。
10. 四维覆盖 ≥95%；`tsc`；`check-exports` 新包计入（更新基线/自检）；提交英文 commit。

**R474（microglia 宿主夹具）**
1. 先更新 pin 到 microglia 1.0.0 对应提交（记录 hash；若 CI 环境离线/克隆路径已有，沿用 `quality`/`microglia-live` 方式）。不新增产品依赖。
2. 扩展 `test/fixtures/microglia/bridge.ts`：支持通过新 `callbacks` 驱动 openTask/begin/complete/outcome/result；保留旧 `observability` 兼容路径（测试两者等价或至少旧测试不破）。
3. 扩展 `recall.ts`：`repair.hint` 包装现有 `recallOnFailure`；可选 `prompt.augment`（默认关闭）；结构类型不变。
4. 写一致性测试：① trace/task、attempt/run、失败/接收归档；② 空召回/异常/超时/无回调提示字节相同；③ 回调顺序与并发 trace 隔离；④ 维度不自动透传；⑤ 校验失败默认不自动写反馈；⑥ 产品包 import 禁令断言（可复用现有检查）。
5. 确认 `test/fixtures/microglia` 不进入任何发布包 tarball（R476 审计会验证 0 可疑路径）。
6. 跑相关测试（含真实 microglia 包依赖的测试）；零模型调用断言（可统计 provider 调用为 0）。
7. 不修改产品包、不改 npm 依赖、不触发付费工作流；提交英文 commit。

**R475（文档、指南、元数据）**
1. 新建英文指南 81（OTEL、维度、验证指标、过滤/聚合示例、隐私/基数、迁移）与 82（节点回调契约、两平面、示例、隔离/超时/字节不变、与旧钩子关系）。
2. 更新指南 77（新事件/维度/收集器/旧 onSpan deprecated）、78（microglia 连接器改用 callbacks 的示例/说明）、07-production（OTEL 接入）。
3. 更新 `CHANGELOG.md`（R470–R475 逐轮 Added/Changed/Deprecated）；新增外部设计文档（英文，简述契约与依赖规则，不写内部计划/CJK）。
4. 包 README：`otel` 新 README；受影响的 `spec`/`ai`/`core`/`openui`/`studio`/`mcp` README 补充选项与示例；`docs` 命令/文档计数更新。
5. 更新 `tools/check-*` 中包数/文档数/预算元数据（11 包；命令注册表；doc inventory）。
6. 中文 `nl2charts-docs`：新增本设计的进度/计划对应条目、`readings/`（如实现记录/证据 JSON）——此项可与 A 轨并行。
7. 运行 `node tools/check-commands.mjs`、`check-doc-inventory.mjs`、`check-secrets.mjs`、`check-changelog.mjs`；修复文档路径/命令登记。
8. 确认英文文档无中文；产品包代码注释全英文；不写死参数出现在示例中不误导。
9. 提交两仓英文/中文符合约定的 commit，并推送。
10. 文档链接检查（内部相对链接/标题锚点）、代码段 TypeScript 语法审阅（不实际运行网络示例）。

**R476（总门禁与发布就绪）**
1. 全量测试：`npx vitest run`（覆盖四维；确认总数/跳过数）；`npx vitest run --config vitest.eval.config.ts --coverage` 与 `node tools/check-eval-coverage.mjs --update`（如新文件不在 eval 账本则确认口径）。
2. `npx tsc -p tsconfig.json --noEmit`；`pnpm build`。
3. 工作流/命令/文档门禁：`tools/check-workflows.mjs`、`check-commands.mjs`、`check-doc-inventory.mjs`、`check-changelog.mjs`、`check-secrets.mjs`、`gate:exports`、`gate:budgets`、`gate:npm-publish`（含 self-test，11 包）。
4. 真实打包 11 个 tarball，审计版本一致、workspace 解析、README/LICENSE/dist/声明目标齐全、0 凭据、0 源/测试/map、测试夹具不泄漏。
5. 更新发布就绪证据 `nl2charts-docs/readings/476/publish-readiness-476.json`（11 包、tarball 字节、API 符号、覆盖率、测试计数、两仓 CI/Pages 状态、`publishSignal`）。
6. 推送两仓并轮询 GitHub Actions 全绿（`ci`、Pages/PoC、必要时 `microglia` 相关 workflow）；如长测试未完成，保留真实状态不伪报。
7. 最终状态汇报：产品完成度、SOTA 差距表（准确率不变，含 BIRD/多轮/语义层）、剩余 0 轮/时间/累计成本。
8. 不执行 npm publish、不打 git tag（留业主）；不提交任何密钥/PAT。

---

## 7. 测试、覆盖率与验收策略

1. **TDD**：每轮先写失败测试（契约/纯函数/真实 SQLite 或真实 OTEL SDK 导出），再实现；不以 mock 替代真实行为（OTEL 用真实 `@opentelemetry/sdk-*` + 内存 exporter；microglia 用真实包/临时目录；SQL 用真实 SQLite）。
2. **逐文件四维 ≥95%**：新增/改动的 `spec` 文件、`otel` 包全部文件、各表面新增分支纳入覆盖率；包级与 eval 组覆盖不下降。
3. **零调用断言**：设计轮与实现轮全部测试不调用外部 LLM/DB；CI 中模型相关 workflow 不触发；费用 ¥0。
4. **行为不变断言**：无 instrumentation 时对 runner/pipeline/graph/openui/studio/mcp 的既有输出做字节级/结构级对比（黄金文件或现有快照测试延续）；空 `PromptAugment`/`RepairHint` 与旧提示逐字节相同。
5. **回调矩阵测试**：每个表面至少覆盖 start/end 配对、异常、超时、取消、无回调、旧钩子共存；节点 payload 只包含允许字段（不含 prompt/rows/密钥）。
6. **维度矩阵测试**：保留前缀拒绝、非法键/值/NaN/超长/超限丢弃并计数、优先级覆盖、并发请求隔离、metrics 允许列表过滤、in-process 分组上限溢出。
7. **OTEL 集成测试**：真实 SDK 下断言 trace/span id 与内部一致、父子关系、LLM/transport/DB 属性、validation 指标与日志关联、采样关闭/metrics 仍计、无 SDK 降级、无内存泄漏（trace 结束后映射表大小回到基线）。
8. **发布门禁**：11 包逐一被 `gate:npm-publish` 覆盖；新包 README/LICENSE/repository.directory/PUB11、bundle 预算、doc inventory、commands 注册、CHANGELOG 无缺口；`check-secrets` 干净；不得使用 `|| true`/`continue-on-error`/跳过测试。
9. **验收命令（每轮重复）**：`npx tsc -p tsconfig.json --noEmit`、`npx vitest run <新增+受影响>`、`node tools/check-*`、`pnpm gate:*`；R476 加全量测试与两仓 CI/Pages。
10. **CI 全绿与提交规范**：每轮以 Lambertyan 名义英文 commit；推送后轮询 GitHub Actions，失败即修不拖延；两仓同步（英文外部文档在 nl2charts，中文设计/进度/计划在 nl2charts-docs）。

---

## 8. 风险、反模式与决策记录

| 风险/反模式 | 处理 | 决策 |
| --- | --- | --- |
| 把 OTEL SDK 引入产品包造成体积/版本粘连 | OTEL 映射独立新包；只用 API peer；无 SDK 时降级；预算门禁 | 通过 |
| 自定义维度基数爆炸（requestId/sessionId/表名列名） | 维度与 `attrs` 隔离；限额+丢弃计数；metrics 允许列表（`metricDimensions`/`dimensionKeys`），默认进程内分组关闭；文档明确低基数属性白名单 | 通过 |
| 回调改坏结果/提示或拖慢查询 | 两平面模型；干预仅两缝且异步超时；上下文只读；观察回调同步隔离；空结果字节不变；默认无回调零分配 | 通过 |
| 回调异常静默丢失 | 转 `CallbackErrorEvent` + `callback.errors` 指标 + 日志 + `observe.callbackError`；业务路径不变 | 通过 |
| traceId 格式变更影响消费者 | 首次 npm 发布前完成；4 处旧测试与文档同步更新；`AskResult.traceId` 保持 string，但升级为 W3C；与 OTEL/microglia taskId 统一 | 接受（预发布窗口） |
| 日志泄密（prompt/SQL/行/密钥） | 默认 `logLevel:'off'`/适配层 `'error'`；`content:'none'`；固定事件码模板；redactor；禁止密钥进入任何事件 | 通过 |
| 语义层/图表校验失败重复计数或污染阶段失败 | 校验事件与 stage 失败语义分离；每校验一次只上报一次；metrics 名称/属性固定并在文档解释 | 通过 |
| 回调成为产品依赖 microglia 的后门 | 任何发布包不 import/提及 microglia 类型；夹具放 `test/fixtures/microglia`；import 禁令测试 + tarball 审计 | 硬约束 |
| 重新掉入付费召回臂陷阱 | 现有读数无正收益；新能力不改默认 prompt；任何准确率臂须先零调用天花板 + 预注册；本计划 ¥0 | 通过 |
| 参数写死导致不同部署不可用 | 限额/超时/桶/日志长度/允许列表全部导出常量+选项覆盖；仅保留内存安全绝对上限并测试 | 通过 |
| 新增第 11 包导致发布门禁/文档/预算漂移 | R475 显式更新 11 包元数据与文档计数；R476 真实 11 tarball 审计与 PUB1–PUB11 self-test；不允许跳过 | 通过 |
| 同步表面（`compileChart`/`validateModel`）引入异步复杂度 | 仅同步观察/校验上报；不提供异步干预；可选参数保持旧签名 | 通过 |
| OTEL 属性/语义约定版本漂移 | 单一 semconv 映射模块 + 导表测试；实现轮锁定 `@opentelemetry/api` 版本范围与锁文件；变更需更新 map 测试 | 通过 |

---

## 9. 产品完成度、SOTA 差距与发布信号

### 9.1 当前状态与完成度

- 已发布就绪基线：round 469 完成，10 包 `ready-to-publish`（npm/tag 留业主），13,494 测试 passed，四维包覆盖 ≥95%；累计付费支出 **¥2.7974**（465 的 ¥2.6954 + 468 的 ¥0.1020），预算上限 ≤¥30。
- 本文件是 Wave 7 的设计交付：**产品代码 0 行改动、模型调用 0、成本 ¥0**；Wave 7 实施进度 0/7 轮（R470–R476 待执行）。完成 R476 后产品完成度回到「以 11 包重新验证的 100%」，当前旧版可发布信号继续有效但**新版本发布应等待 R476 门禁**。

### 9.2 SOTA 量化差距（本设计不改变准确率读数）

| 指标 | nl2charts 当前 | SOTA / 对照 | 差距与原因 | 反超路径 |
| --- | --- | --- | --- | --- |
| BIRD dev 单轮 EX | 65.93%（1,532 题）；60 题切片 65.00%→66.67%（+1.67pp，p=1.0，轴已关闭） | AskData 83.40 / GrainSQL 82.95 / DataGallery 82.39；DeepEye 基线 74.48 | 差 13.5–17.5pp；失败集中在 predicate/table-set 等，提示-only 机制已证伪（465/468）；竞品依赖更多调用/训练 | 仅剩训练/多调用体制，超出当前 prompt-only 不变量；不重开已关闭臂 |
| 多轮 SQL（SParC / CoSQL） | 66.14% / 68.67%（有界对话卡，465） | MTSQL-R1 79.0 / 79.9（训练态）；提示-only GPT-4.1 60.9 / 61.8 | 落后训练态 12.9 / 11.2pp；高于提示-only 前沿，剩余差距属微调/RL | 训练/RL 不在本库范围；提示-only 不再开新臂 |
| 语义层标准与准确率影响 | 8 类指标/Ossie 0.1.1/三目标编译；Cube +17–23pp、dbt 100% in-scope 等外部读数 | Apache Ossie 已进孵化器；治理与编译器优势在「一次定义编译三目标」 | 差距在模型作者覆盖率（约 1/6 列）而非编译器；本设计只加通用可观测性/回调，不改目标 | R470–R476 为产品成熟度（运维/集成/可观测），不宣称准确率 SOTA；准确率需新预注册机制或训练预算 |

**是否已 SOTA**：准确率仍**不是** SOTA（BIRD/多轮落后上表竞品，且已识别差距主要不在提示层）；产品工程能力（可观测性、插件化集成、发布成熟度）在本轮补齐后将具备与主流生产级语义层/agent 工具竞争的工程面，但不得据此宣称准确性 SOTA。

### 9.3 剩余步骤、轮次、时间、成本汇总

| 步骤 | 轮次 | 可并行 | 时间（墙钟） | 成本（CNY） |
| --- | ---: | --- | ---: | ---: |
| 遥测契约 v2（spec） | R470 | 否（R471 同包前置） | 2.0 h | ¥0 |
| 回调契约（spec） | R471 | 否（R470 之后） | 1.5 h | ¥0 |
| 表面接线 A（core/ai/provider）∥ 表面接线 B（openui/chart/studio/mcp）∥ OTEL 适配包 | R472 / R473 | **可并行 3 轨**（R473 新包；R472B 独立包；R472A 独立包） | 1.5–2.0 h（并行段） | ¥0 |
| microglia 宿主夹具与一致性（不触产品包） | R474 | 可与 R473 后段并行（R471/R472A 完成后可启动） | 1.5 h | ¥0 |
| 英文/中文文档、元数据、11 包发布门禁适配 | R475 | **可双轨**：nl2charts 文档元数据 ∥ nl2charts-docs 同步 | 1.5 h | ¥0 |
| 总门禁、11 tarball 审计、两仓 CI/Pages、就绪信号 | R476 | 否（收口） | 1.0 h | ¥0 |
| **合计** | **7 轮** | 最大并行度 3 轨 | **约 9.5 h**（串行约 11.5 h） | **¥0** |
| 可选：microglia 召回准确率臂 | 未排期 | 需先零调用天花板+预注册批准 | 不适用 | ¥0（默认不做；上限规则 ≤¥10/臂） |

**剩余付费预算**：累计已花 ¥2.7974 / ≤¥30；本计划新增花费 **¥0**；R476 后剩余迭代 0（本计划内），产品重新可发布（11 包），npm 发布与 git tag 仍留业主。

---

## 10. 参考依据（本次实读）

- `nl2charts`：`packages/spec/src/observability.ts`、`span.ts`、`ir.ts`、`index.ts`；`packages/core/src/runner.ts`、`semantic/compile.ts`、`semantic/stage.ts`；`packages/ai/src/pipeline.ts`、`observe.ts`、`provider.ts`、`conversation.ts`、`graph-ask.ts`、`plan.ts`、`interpret.ts`、`choice.ts`；`packages/mcp/src/ask.ts`、`graph-tools.ts`、`semantic.ts`；`packages/openui/src/adapter.ts`；`packages/studio/src/validate.ts`；`docs/guide/07-production.md`、`77-observability-metrics-and-callbacks.md`、`78-microglia-connector.md`；`docs/design/host-memory-contracts.md`；`test/fixtures/microglia/*`；`test/*observability*`；`tools/check-npm-publish.mjs`。
- `nl2charts-docs`：`技术设计方案.md` §§553–567、`进度追踪报告.md` 2.487–2.496、`项目推进计划.md` Z.283–Z.292、`Host-integration-contract.md`。
- `microglia`（`d7b1744`，三包 1.0.0）：`README.md`、`docs/ARCHITECTURE.md`、`docs/USER-GUIDE.md`（§4.4 宿主生命周期、包与稳定结构面）、`packages/microglia/src/index.ts`、`capture/index.ts`、`capture/microglia.ts`、`capture/options.ts`、`protocol/index.ts`、`eval/nl2charts-host-connector.ts`、`eval/nl2charts-host-pack.ts`。
- `microglia-docs`（`467cf86`）：`TECH-DESIGN.md`、`PROGRESS.md`、`ROADMAP.md`、`SOTA-PATH.md`（P1–P4 状态、nl2charts lane 账本与 R474d 结论）、`IMPLEMENTATION-PLAN.md`。
