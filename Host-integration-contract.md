# Host integration contract（宿主集成契约）

本章写给把 `@agentix-e/nl2charts-openui` 当作表现层的**外部仓库**：有哪些入口、每个结果形状保证什么、
哪些值是契约哪些只是诊断、宿主如何钉住契约、数据如何到达渲染器、以及公共 registry 尚无包时兄弟仓库
如何从源码构建并消费。与 `AgentiX-E/nl2charts` 的 `docs/guide/76-host-integration-contract.md` 同源，
对应代码 issue `AgentiX-E/nl2charts#3`（六点均已在 round 366 落地）。

## 1. 入口与导出

| 入口 | 用途 | 引入依赖 |
| --- | --- | --- |
| `@agentix-e/nl2charts-openui` | 编译、数值守卫、参数守卫、merge、A2UI/email 投影、错误词表、契约摘要、评分与成本 | `acorn`、`spec`、`core`、`chart` |
| `@agentix-e/nl2charts-openui/host` | `hostAdapter`、`createHostLibraryContract`、`createHostDataRegistry`、`registerData`、`readData`、`clearData`、`numericPropNames`、`COMPONENT_SPECS`、`HOST_FRAMEWORKS` | 同上，外加宿主注入项 |
| `@agentix-e/nl2charts-openui/react` | `./host` 的已废弃别名——同一批函数对象，仅改名 | 同 `./host` |

根入口导出：`compileChart`、`assertNoDataLiterals`、`dataLiteralsIn`、`isDataComponent`、
`DATA_COMPONENTS`、`QueryArgs`、`assertQueryArgs`、`handleToolRequest`、`toToolSpecs`、`ERROR_MAP`、
`PRESENTATION_CODES`、`errorsToRepairPrompt`、`presentContractHash`、`componentSignaturesHash`、
`presentationCodesHash`、`hostContractDigest`、`markGroupsCoverChart`、`COMPONENT_SPECS`、`signatureOf`、
`numericPropNames`。

`createReactLibraryContract === createHostLibraryContract` 是对象同一性：旧名是同一函数的 re-export，
不是包装，已有 React 集成不改也能跑，迁移只是改名。

## 2. 编译结果与看板描述符

`compileChart({ question, rows, columns?, preferredMark?, title?, alt?, queryRef?, queryRefOrder? })` 返回
`CompiledChart`：

| 字段 | 含义 |
| --- | --- |
| `mark` | 服务端选定的 mark |
| `decidedBy` | 恒为 `'server'` |
| `preferredMark?` / `preferredMarkAdopted` | 调用方请求的 mark 以及服务端是否恰好同意；偏好绝不决定 mark |
| `option` | 渲染器绘制的 ECharts option |
| `props.queryRef` / `props.alt` | 传给宿主的组件 props（`Nl2Chart` / `Nl2Table` / …） |
| `numericProps` | `props` 中数字字面量的个数；`0` 是承诺 |
| `renderable` | lint 与 support 是否允许渲染 |
| `ir`、`lint`、`support` | 中间表示与诊断——供检查，不是可解析契约 |

空结果集抛 `NL2C_E_EMPTY_RESULT`；没有 mark 能画的形状抛 `NL2C_E_NOT_SUPPORTED`（附被拒 mark 与理由），
不存在部分图表。

## 3. 组件与签名

五个组件规格构成宿主契约：

| 组件 | 签名 | 数据组件 |
| --- | --- | --- |
| `Nl2Chart` | `Nl2Chart(queryRef: string, alt: string, title?: string)` | 是 |
| `Nl2Table` | `Nl2Table(queryRef: string, alt: string, pageSize?: number)` | 是 |
| `MetricCard` | `MetricCard(queryRef: string, label: string, format?: string)` | 是 |
| `Narrative` | `Narrative(text: string)` | 是 |
| `Card` | `Card(title?: string, gap?: number, columns?: number)` | 否（布局） |

宿主用自己框架实现这些组件，或用框架无关投影（A2UI、email）。宿主把 `defineComponent(name, props)` 与
`createLibrary(components)` 注入 `hostAdapter(framework, injection)`；`framework` 只记录、不分支，因此
`hostAdapter('solid', …)` 是受支持调用。库暴露 `prompt()` 时 `contract.prompt` 用它，否则回退
`SYSTEM_PROMPT`。

## 4. 闭集错误码与修复文案

`ERROR_MAP` 共 **18 条**：15 个产品码（`NL2C_E_*`）与 3 个呈现码 `A2UI_SURFACE_INVALID`、
`EMAIL_UNSAFE`、`TOOL_ARGUMENT_DENIED`。每条都带 `message`、`repair`（祈使句）与 `retryable`（只有
外部故障码可重试）。

`errorsToRepairPrompt(codes)` 去重、排序并为每个码返回一条指令。未知码不被丢弃：映射为诚实的
“无映射”提示，而不是猜一个修复。

## 5. 契约摘要与钉住方式

| 摘要 | 输入 | 变化意味着 |
| --- | --- | --- |
| `presentContractHash()` | `PRESENT_CONTRACT` keys、`MARK_GROUPS` keys 与各组排序后的 marks | mark 契约变化；当前值 `8184e0b1` |
| `componentSignaturesHash()` | 每个 `COMPONENT_SPECS` 条目的 name、data 标志、渲染签名、prop 声明 | 组件或 prop 变化；钉住它的宿主必须重建 |
| `presentationCodesHash()` | `PRESENTATION_CODES` 与 `ERROR_MAP` 每条的 message、repair、`retryable` | 错误词表变化 |
| `hostContractDigest()` | 以上三者合成一个值 | 完整宿主契约变化 |

启动时钉 `hostContractDigest()`，若与构建时的值不同则 fail closed——这是防止两个节点画出不同图表的
守卫。`presentContractHash()` 单独不会因新增 prop 或呈现码而变，其文档注释与包 README 已写明。

## 6. 数据注册表的生命周期

组件 props 只携带 `queryRef`，行数据通过带外通道到达。`registerData(queryRef, rows)` 按引用存，
`readData(queryRef)` 取，`clearData()` 清空。这三个模块级函数是同一个默认注册表的薄包装。

默认注册表是模块状态：每个已加载的 bundle 副本一份，跨副本不可见（服务端与浏览器 bundle，或同页两个
bundle），同进程多租户共享一份。以上任一情形都应为渲染会话创建独立注册表并传给渲染器：

```ts
const registry = createHostDataRegistry();
registry.registerData('q:1', rows);
```

各注册表彼此隔离且与默认实例隔离。空 `queryRef` 被拒绝：`registerData needs a queryRef`。

## 7. `queryRef` 的推导

`compileChart` 未收到 `queryRef` 时推导 `query:${hashRows(rows)}`。`hashRows` 规范化每一行（键排序、
值归一）并**按给定行序**折叠：同一结果集不同行序得到不同引用。传 `queryRefOrder: 'sorted'`（或
`hashRows(rows, { order: 'sorted' })`）可按行多重集识别而与顺序无关，或自行传入 `queryRef`。按引用缓存
行的宿主必须清楚自己用的是哪一种。

## 8. 守卫与规格的同步

`isDataComponent(name)` 回答某组件是否不得携带数字字面量。`COMPONENT_SPECS` 是“有哪些组件、哪些带数据”
的权威来源；`DATA_COMPONENTS` 是守卫集合，除四个带数据规格外保留五个历史图表名（`BarChart`、
`LineChart`、`PieChart`、`AreaChart`、`Series`）。包测试断言每个 `data: true` 的规格条目都被守卫、
且历史名是规格之外仅有的名字，所以新增带数据组件却忘记守卫会让构建失败。

## 9. 从兄弟仓库构建与消费

公共 registry 尚未发布 `@agentix-e/nl2charts-*`，且从兄弟仓库做离线 workspace 安装可能因无关 tarball
失败。受支持路径是直接打包源码：

- 入口：`packages/openui/src/index.ts`（`.`）、`packages/openui/src/host.ts`（`./host`）、
  `packages/openui/src/react.ts`（已废弃的 `./react`）；
- peers：`react`、`react-dom`、`zod` 可选——源码不导入它们；打包期必需 `acorn`、
  `@agentix-e/nl2charts-spec`、`@agentix-e/nl2charts-spec/present`、`@agentix-e/nl2charts-core`、
  `@agentix-e/nl2charts-chart`；
- 契约导出：第 1 节的根与 host 列表。`packages/openui/test/host.test.ts` 读取包 README 的导出表并断言
  每个名字可解析，重命名会在本包 CI 失败而不是在消费者的打包器失败；
- workspace `tsconfig.json` 同时映射 `@agentix-e/nl2charts-openui/host` 与
  `@agentix-e/nl2charts-openui/react`，源码解析可直达规范入口。

## 10. 哪些数字属于上游

文档中引用的数字归属于旁边写明的测量工具与语料。上游测得的读数不是本包的测量：
`thesysdev/openui` 的 token 表（4,800 vs JSON-Render 10,180 vs Thesys C1 JSON 9,948，上游用 tiktoken
在 GPT-5 上测得）即一例。本仓库自己的头条读数都带语料与 run id——BIRD Mini-Dev 496/498、dev split
三臂推进 42.2% / 60.6–61.0% / 61.4–61.5% 以及加 prompt 与选择器的 63.0%、守卫 29 次攻击 0.0% ASR 且
100% utility 对比未守卫 69.0%、schema-linking recall@3 20.0% / 56.0% / 84.0%、语义编译器 200/200 相等
与 CTE 7.40 → 4.88。文档引用数字时必须写明产生它的测量工具。

## 宿主不得做的三件事

1. **不得从客户端发送 SQL。** `QueryArgs` 按名拒绝 `sql`、`statement`、`query`、`ddl`、`script`、
   `exec`，并在任意字段名下拒绝语句形状的值；工具只接受问题或 `queryRef`。
2. **不得把值放进组件 props。** 数值守卫拒绝数据组件内的数字字面量与裸数字数组；值只通过注册表以
   `queryRef` 到达。
3. **不得让模型决定 mark。** `compileChart` 在服务端决定，调用方偏好仅在与服务端选择一致时记入
   `preferredMarkAdopted`。
