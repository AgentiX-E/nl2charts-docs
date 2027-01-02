# Text2Viz / nvBench 2.0 反超设计与推进计划（round 502）

> **结论先行。** nvBench 2.0 是本产品最大的 SOTA 差距：我方 dev 最优发货读数 **34.92 F1@3**（`deepseek-reasoner`，`count,corpus,corpus2,steps` + 发货约束 `count-group-color`），对官方 prompting baseline **58.96** 差 **24.04pp**，对训练型 SOTA **Step-Text2Vis 81.50** 差 **46.58pp**；而 dev 的 k=3 算术天花板是 **84.96**（SOTA 已用掉 95.9%）。根因不在"模型不认识列"——1,518 条预测里 **0 条**列名不存在于 schema；失败是**列的选择与摆位**：465 条首个分歧在 `field`，其中 **327 条（70.3%）**属于"另一条 gold 在别的通道用了这列（167）/ gold 在别的通道用了这列（151）/ 表里有而 gold 不用（138）/ 通道留空（9）"。本计划提出 **GVS（Generate–Verify–Select）** 三层训练免费 harness：一次付费调用不变，新增**候选池 → 意图接地+通道条件打分 → 四类验证 → F1@K 最优排序选择**，把"追加候选"改成"重排进前 k 个计分槽位"（本仓 r362 的 `schema-enumerate` −0.98pp 正是追加在三名之外）。第一阶段目标 dev reasoner **42–48**、chat **39–45**；第二阶段逼近/超过 58.96；81.50 属于需用户决策的训练分支。核心路径 **10 轮、6–8 小时、约 ¥56（区间 ¥50–65）**；全路径 **12 轮、¥95–150**。本轮零模型调用、¥0。

- 文档范围：本文是 round 502 的设计与计划主文档；英文外部设计文档随实现轮（R505 起）进主仓 `docs/design/`。
- 证据文件：`readings/502-nvbench/{outcome,sota-gap,mechanisms,plan}.json`。
- 不改变任何已发布读数：官方协议 68.65%（Text2Cypher）、nvBench 34.92/36.54、Text2Vis 44.94%、BIRD 64.31% 全部冻结。

---

## 1. 坐标系：先纠正三处容易自欺的地方

### 1.1 ceiling 是"指标算术性质"，不是候选池 oracle

`eval/nvbench2/facts.ts` 的 `ceilingOf(size, k) = 2·min(k, size)/(k+size)`，按题平均。dev 的 gold 集大小分布为 2→311、3→169、4→158、5→112（共 2,321 条 gold，均值 3.095），因此：

| k | dev 算术天花板 | 说明 |
| ---: | ---: | --- |
| 1 | 52.32 | 每题只计第一张图 |
| 3 | **84.96** | 每题前三张图；SOTA 81.50 = 天花板的 **95.9%** |
| 5 | 74.25 | precision 分母固定为 5 而 gold 均值 3.09，多出的槽位被指标本身惩罚 |

这解释了两件此前容易误读的事：

1. **`width`（ask=5）失败不是提示词问题，是 metric 问题**：多要两张，precision 分母变大，除非能命中不同 gold，否则 F1@3 必降（实测 chat dev 27.80 vs 28.12，完成 token +37%）。
2. **`k=5 反而更差` 同源**：答案集宽度不是越大越好；正确做法是在 **k=3 内选对、排对**。

另有一条判分事实决定排序策略：`judge.ts` 对每题只取 `predictions.slice(0, k)`。**顺序就是答案的一部分**；任何追加在第 3 张之后的候选对分数为零贡献。r362 的 `schema-enumerate` 加了 639 张图却 −0.98pp（CI [−1.34, −0.64]），原因正是"加在末尾"；`--max-added 1/2` 六个重放全部复现同一负值，证明不是 bug。

### 1.2 我方已冻结读数（同一 judge，同 split）

| 臂 | split | 模型 | 规则 | 未加约束 F1@3 | 加 `count-group-color` | 成本 |
| --- | --- | --- | --- | ---: | ---: | ---: |
| 发货（chat） | dev 750 | `deepseek-chat` | count, ranks, corpus, corpus2, steps | 28.20 | **31.96**（+3.76） | ¥2.82 |
| 发货（reasoner） | dev 750 | `deepseek-reasoner` | count, corpus, corpus2, steps | 32.23 | **34.92**（+2.70） | ¥19.72 |
| 发货（chat） | test 751 | `deepseek-chat` | 同上 | 30.51 | **33.02**（+2.51） | ¥2.85 |
| 发货（reasoner） | test 751 | `deepseek-reasoner` | 同上 | 30.51（684 题计分） | **32.72**（+2.21）→ 补答 97 题后 **36.54** | ¥25.43 + ¥2.35 |

`count+corpus+corpus2`（无 steps）在 dev 为 chat 22.39 / reasoner 31.07；`steps` 在 chat 值 +3.93pp、在 reasoner 只 +1.16pp 且未单独分离（分层规则集因此允许 chat 带 `ranks`、reasoner 不带）。

### 1.3 SOTA 表与差距（dev，F1@3）

| 系统 | 模型/训练 | F1@3 | 对 SOTA 差距 | 对 prompting baseline 差距 | 占天花板 84.96 |
| --- | --- | ---: | ---: | ---: | ---: |
| **Step-Text2Vis**（Step-NL2VIS） | Qwen2.5-7B-Instruct + SFT(6,377) + Step-DPO(750 dev) | **81.50** | — | +22.49 | 95.9% |
| Qwen3-235B-Step | prompted stepwise，训练免费 | 78.62 | −2.88 | +19.63 | 92.5% |
| Qwen2.5-7B-SFT | 监督微调 | 75.79 | −5.71 | +16.80 | 89.2% |
| Claude-3.5-Haiku | 直接提示 | 75.63 | −5.87 | +16.64 | 89.0% |
| GPT-4o-Step | 逐步提示 | 60.78 | −20.72 | +1.79 | 71.5% |
| GPT-4o | 直接提示（官方 prompting baseline） | 58.96 | −22.54 | — | 69.4% |
| **nl2charts（reasoner，发货）** | 训练免费，DeepSeek | **34.92** | −46.58 | −24.04 | 41.1% |
| **nl2charts（chat，发货）** | 训练免费，DeepSeek | **31.96** | −49.54 | −27.00 | 37.6% |

**官方读数核验（2026-12-31）：** arXiv `2503.12880`（NeurIPS 2025 D&B）、官方站 `nvbench2.github.io`、仓库 `HKUSTDial/nvBench-2.0` 与 Benchmark Almanac 均未出现比 2025-03 更新的公开 SOTA；HF 无 Step-Text2Vis 权重。**不存在"再等等就有更大模型"的捷径，也不存在训练免费反超 SOTA 的已知公开路径**；但**追平 prompting baseline 58.96 在算术上可达**：从 34.92 到 58.96 需约 534 条新增命中，而仅 `field` 面可修 327 条、`channels` 面 238 条，合计 565 条（按每题每命中 ≈ +0.045pp 估算）。这是第一阶段设 58.96 为硬目标的依据。

---

## 2. 前沿文献与领军竞品源码研究（已逐条核实来源）

### 2.1 官方 nvBench 2.0 的关键构造（已读源码）

- 仓库结构：`code/{data_synthesis_pipeline,evaluation,model_finetune/{sft,step-dpo},prompt_experiment}`。
- 数据是**反向生成**：从无歧义的种子可视化出发，把"列集/变换/通道/图型"替换为歧义节点（列用 ConceptNet 别名 + LLM 精化），再用 ASP 求解器枚举**全部有效解释**，生成 NL 查询与六步推理路径。**因此 gold 集本质是可枚举的**：一题多解来自"每个歧义节点 × 每个取值"的笛卡尔积；`corpus2` 机制（枚举剩余自由轴列）正是由此而来。
- 六步 prompt：数据列与过滤 → 变换 → 图型 → 通道映射（含 dtype 矩阵）→ 补隐式通道 → 补隐式变换与过滤。
- `sft/sft_template.py`：输入 `table_columns`、`column_examples`、`unique_value_counts`、`nl_query`；训练目标为 `<step_1>…<step_6>` 或纯 JSON。`sft.py` 用 Unsloth + TRL + PEFT/LoRA；`step-dpo/stepdpo_trainer.py` 改写 `DPOTrainer.tokenize_row` 做逐步偏好对。
- `evaluation/evaluation.py`：逐题取前 i 个预测与 gold 做贪心一对一，计 Hit/Recall/Precision/F1@K；有 `normalize_chart_order`、`reverse_axes_if_needed`、`deep_compare_charts`。我方 `eval/nvbench2/judge.ts` 是它的移植（`diff.py` 直接 import 原实现对照），**不是仿写**。

### 2.2 可复刻机制清单（训练免费，或训练分支单列）

| # | 来源 | 机制（源码/论文可查） | 对本仓的对位 | 采用方式 |
| --- | --- | --- | --- | --- |
| 1 | nvBench 2.0（arXiv:2503.12880） | 六步结构化推理；gold 集由自由轴枚举构造 | `steps` 已有但只产出文本块；gold 集结构已知 | 六步答案**逐字段解析**并验证（DeepVIS 同源），不再只看 `STEPS:` 文本 |
| 2 | DeepVIS（arXiv:2508.01700；`VICA-Lab-HKUST-GZ/DeepVIS`） | CoT 每步可检查、可修正；`nvBench-CoT` | `eval/nvbench2/core/verify.ts` | 每一步的中间答案成为验证器输入 |
| 3 | RL-Text2Vis（arXiv:2601.04582；`vis-nlp/RL-Text2Vis`） | 奖励分解 `R=0.50R_text+0.25R_code+0.25R_vis`，`R_code=0.5I_exec+0.5I_intent` | 验证器与打分特征 | **只借两个可验证子项**（执行、意图），不借 GRPO |
| 4 | PMVis / PMVisAgent（arXiv:2605.29692；`wxxv/PMVis`） | 三角色 + ReAct；四类工具：Syntax / Schema / SQL Executor / Intent Matcher | `core/verify.ts`、`exec-verify.ts` | 四类验证器全量复刻为训练免费工具；确定性修复优先，模型补调仅对验证失败样本 |
| 5 | **RSIV-Harness**（arXiv:2610.35316） | **冻结 LLM 权重**，用失败轨迹递归改写 harness；anchor 检查 `V(H')≥(1−ε)B`、memory、edit budget、champion 回滚 | `eval/nvbench2/mine.ts` + `closed-levers.json` + MDE 门 | 把"零调用残差普查"自动化成候选挖掘，带保护记忆与回滚 |
| 6 | nvAgent（arXiv:2502.05036；`geliang0114/nvAgent`） | Processor（模式解释/分类）→ Composer（sketch-and-fill 生成 VQL）→ Validator（执行引导 + 错误反馈修复） | `core/intent.ts` → `core/pool.ts` → `core/verify.ts` | 引入**中间表示**（ChartIntent）再编译成 Vega-Lite，验证发生在中间表示上 |
| 7 | **MetaGround**（IEEE FAIR 2026；Zenodo 22162608，MIT，21.9 MB） | **已知可视化结构下的通道条件字段重排**（frozen parameters + runners） | `core/rank.ts` | 对已选通道，给每个通道维护有序字段候选，而不是一个字段 |
| 8 | 中文期刊《自然语言查询的歧义识别与互补可视化生成》（2026-12-23 网络首发） | 双向语义匹配短语→字段；按字段类型/聚合算子/视觉编码打分；**质量加权覆盖增益**在固定预算下选互补图 | `core/rank.ts` 的集合选择 | 覆盖增益选槽；歧义短语触发"一图一解释"的槽位分配 |
| 9 | 本仓 `eval/nvbench2/constraints.ts` 与 `packages/chart` | 闭式约束（`count-group-color` 已发货 +2.2~3.8pp） | 复用 | 验证器的确定性修复动作之一 |
| 10 | VisCodeBench（arXiv:2611.02353）+ 本仓 `viscodebench-score.ts` | 执行/数据相似度评分，引擎已移植（13/13 oracle） | `exec-verify.ts` | 复用执行校验，不加依赖 |

**不可比、不采信：** RL-Text2Vis 的 NVBench 1.0 结果是 1–5 Likert，不能与 F1@3 同表；中文论文的 77.7% 集合 F1 是 nvBench 2.0 + 1.0 混合集，只能当机制证据；Text2Vis / VisEval / nvBench 1.0 的输入观测与指标不同，按 ADR-147 禁止合并（我方 44.94% 与 34.92% 必须成对出现、分开声明）。

### 2.3 从研究落成的五条设计结论

1. **不要"加宽"，要"重排"**：`schema-enumerate` 的负结果 + `width` 的负结果 + ceiling 随 k 下降，三条证据指向同一结论——k=3 的槽位要用**高命中概率**的候选填满并排在前三。
2. **失败是可验证的"摆位/覆盖"问题**，不是 schema linking 问题：`offSchema=0`。因此验证器与重排器是正确工具，提示词不是（三轮提示改动全在噪声内）。
3. **gold 集是构造出来的**：一题多解 = 歧义节点的笛卡尔积，所以"按通道枚举候选 + 覆盖选择"比"让模型自由发挥"更接近数据生成过程。
4. **模型仍是最大单一杠杆**（tier +9.82pp），但**不能靠提示词拿到**；下一步是让同一模型输出进入一个会**纠错**的管线（chosen 167/misplaced 151/unused 138）。
5. **每一步都要能验证**：结构化步骤 → 验证器 → 确定性修复 → 只有验证器说"必须问模型"时才花第二次钱。

---

## 3. 根因量化（全部来自已冻结读数，未新花钱）

### 3.1 `field` 面的 465 条：分类学而非数量

`eval/nvbench2/metrics.json` 的 `arms.repairs`：1,518 条预测中 465 条首个分歧在列，其中——

| 类 | 条数 | 含义 | 需要的机制 | 本计划对应 |
| --- | ---: | --- | --- | --- |
| `elsewhere` | 167 | 选了"同题另一条 gold 在同一通道"的列 | 通道内字段覆盖：把同角色候选排进槽位 | 意图接地 + 通道条件重排 + 覆盖选择 |
| `misplaced` | 151 | 选对了列，但放在了另一条 gold 用的通道 | 通道-列匹配：类型矩阵 + 角色先验 + 置换候选 | 通道条件打分 + swap 候选 + 验证 |
| `unused` | 138 | 选了表里有、任何 gold 都不用的列 | 意图接地降权 | grounding 分数 + 无证据扣分 |
| `absent` | 9 | 该通道留空 | 补隐式通道（已有 `count-group-color` 的成功先例） | 验证器提示 + 补通道候选 |
| `offSchema` | 0 | 列不存在于 schema | — | 无需 schema linking |

**可修上界 327 条（70.3%）**。此外 `channels` 首错 238、`mark` 116、`aggregate` 34、`transform` 73（`basic` 复刻臂首错分布；发货臂同量级，见 `arms.repairs` 与 §4.9 的验证器设计）。

### 3.2 每命中一图的边际价值

对一题有 s 条 gold、输出 3 张图且匹配 m 条：`F1 = 2m/(3+s)`。按 dev 分布求期望：`E[2/(3+s)] = 0.3385`，除以 750 题得 **每多命中 1 张图 ≈ +0.045pp**（若模型只输出 2 张，precision 分母为 2，边际更高，约 +0.055pp）。由此：

- 327 条全修 ≈ **+14.7pp**（上界，假设零回归）；
- 按 **35–50%** 真实修复率 ≈ **+5.0~7.4pp**（第一阶段目标的依据）；
- 从 34.92 到 58.96 需 **≈534 条**新增命中；`field`(327) + `channels`(238) = 565，说明 58.96 在算术上落在训练免费可达区间，但要求通道/摆位维度也高比例修复，因此列为第二阶段目标而非承诺。

### 3.3 已关闭轴（不得重犯，来源 `eval/baseline/closed-levers.json` 与 `docs/benchmarks.md`）

| 轴 | 实测结果 | 为何关闭（对我们的启发） |
| --- | --- | --- |
| `schema-enumerate` | reasoner dev **−0.98pp** [−1.34,−0.64]；chat dev −0.44；chat test −0.38 | 追加在三名之外，judge 只看 `slice(0,k)`；**机制必须参与排序而非追加** |
| `width` ask=5 | chat dev 27.80（k=3）/27.70（k=5）对 28.12；3.85 图/题 | 多出的槽位靠低概率图填充，precision 降；**槽位质量 > 数量** |
| `mirrors` | reasoner +0.34 [−0.31,0.99]；chat +0.08 [−0.54,0.67] | 盲目镜像花掉一个槽位；**只在打分确有优势时选镜像** |
| `spread` | no-op | 96.8% 条目已引入新列，机制无约束对象 |
| `ranks`（reasoner） | −0.23pp [−1.63,1.26]，prompt +42% | reasoner 已知唯一值数；分层规则保留 chat 用 |
| `dtype`、`filter-literal-coercion`、`mark-from-encoding` | 未过 +2.0pp 门 | 提示层无效；闭式候选峰值 +0.29pp |
| 三次提示改动（`spread`/`dtype`/`mirrors`） | 均未分离 | "提示可让模型枚举，不能让集合完整" |

---

## 4. 最高标准设计：GVS（Generate–Verify–Select）

### 4.1 设计原则（10 条，任何实现不得违反）

1. **一次付费调用不变**：主调用仍为 1 次/题；候选池与验证零 LLM 调用；补调只对"验证器判定的可修失败"且受预算守护。
2. **排序即答案**：选择器输出**有序**前 k 个候选；绝不做"追加式"扩展。
3. **gold 不可见**：核心类型不携带 gold 字段（与 `eval/text2vis/arbitrate.ts` 的 `Dispute` 同款类型级保证）；测试断言字段清单。
4. **纯函数核心**：`core/*` 不读网络、不读时钟、不读随机数（显式 seed），可逐字节重放。
5. **验证先于花钱**：schema/类型/意图校验零成本；只有 `verify` 返回 `needsModel` 才允许补调。
6. **可解释与可审计**：每个候选带 `source`、特征向量、验证码、最终边际分。
7. **供应商可注入**：LLM 走 `@agentix-e/nl2charts-ai` 的 `LlmProvider`；Embedding 走可注入接口（智谱 embedding-3 主、仓内离线 onnxruntime-node 包（embed-code-node） 离线备）。
8. **强弱分层**：chat 与 reasoner 共享一切核心，只在规则集（`ranks` 给 chat）与 `maxTokens` 分叉。
9. **零成本先证伪**：每个机制先过 `replay-pool` 冻结重放，再预注册，再派发。
10. **产品默认路径不变**：GVS 只进 `eval/nvbench2` 与 `packages/chart` 的 opt-in 接口；不改变产品零模型默认输出，除非另有发货读数。

### 4.2 分层架构与子包布局

```
packages/chart/src/                  # L0 产品契约（既有）
  constraints.ts                     #   count-group-color 等闭式约束（已发货）
  dtypes.ts / chart-ir / lint        #   类型与编译（既有）
        ▲ 被依赖（eval 只能 import，不得反向）
eval/nvbench2/
  core/                              # L1 纯函数核心（新，零网络/零密钥/零 gold）
    types.ts                         #   Candidate / Encoding / GroundingEdge / Verdict / Scored
    intent.ts                        #   问题切词、列提及、值命中、聚合/过滤/排序/变换线索、歧义短语
    schema.ts                        #   列清单、dtype、唯一值数、样本值（复用 check.ts/dtypes.ts）
    pool.ts                          #   候选池枚举（受控编辑 + 模型提案规范化 + 去重）
    verify.ts                        #   四类验证器（schema/type/mark/aggregate/filter/grounding）
    rank.ts                          #   特征、打分、覆盖增益集合选择、排序
    signature.ts                     #   语义签名（去重与相似度）
  providers/                         # L2 供应商适配（注入式）
    llm.ts                           #   LlmProvider 工厂、超时/重试/限流/预算守卫（复用 ai 包）
    embedding.ts                     #   Embedding 接口 + 智谱 embedding-3 + 离线 fallback + 磁盘缓存
  pipeline/                          # L3 编排
    gvs.ts                           #   runGvsCase：generate → pool → verify → rank → select → trace
    repair-loop.ts                   #   验证失败驱动的确定性修复与（可选）补调
    trace.ts                         #   每问题 trace 的序列化（可审计、可回放）
  replay-pool.ts                     # L3 离线重放定价器（零调用，读冻结 artifact + 选择器）
  grounding-probe.ts                 # L3 零调用可行性探针
  exec-verify.ts                     # L3 执行验证（pandas worker，Runner）
  mine.ts                            # L3 RSIV 式残差挖掘（零调用）
  arm.ts                             # L4 编排入口（既有，逐步改为调用 L3）
  metrics.json / compare.ts / budget.ts / judge.ts / facts.ts / residual.ts / ...
test/                                # 与源文件同名的真实测试（无 mock）
.github/workflows/nvbench2-*.yml     # 派发与检查
eval/baseline/                       # 预注册、closed-levers、既有基线
```

依赖方向严格单向：`packages/chart` ← `core` ← `pipeline` ← `arm.ts`；`providers` 只被 `pipeline` 调用；`core` 不 import provider。仓库既有 layering 门禁必须通过。

### 4.3 核心数据结构（TypeScript 草案）

```ts
export type FieldType = 'category' | 'quantitative' | 'temporal';

export interface FieldRef { readonly name: string; readonly type: FieldType }

/** One channel assignment a candidate proposes. */
export interface ChannelSpec {
  readonly field: string;                 // schema column name
  readonly aggregate?: 'count' | 'sum' | 'mean' | 'min' | 'max';
  readonly bin?: 'year' | 'month' | 'day';
}

export interface ChartCandidate {
  readonly id: string;                    // deterministic: sha1(signature)
  readonly source: 'model' | 'swap' | 'replace' | 'mirror' | 'add-channel' | 'aggregate' | 'transform' | 'filter';
  readonly mark: string;                  // one of SPEC_MARKS
  readonly encoding: Readonly<Record<string, ChannelSpec>>;
  readonly transform?: readonly Record<string, unknown>[]; // filter/bin, canonical
  readonly signature: string;             // semantic signature (dedupe / similarity)
  readonly originRank?: number;           // position in the model's reply
}

export interface Mention {                 // evidence that the question talks about a column/value
  readonly field: string;
  readonly kind: 'exact-name' | 'token' | 'value' | 'alias' | 'embedding';
  readonly score: number;                 // 0..1
}

export interface GroundingMap { readonly edges: ReadonlyArray<Mention>; readonly byField: ReadonlyMap<string, Mention[]> }

export interface Verdict {
  readonly ok: boolean;
  readonly codes: readonly VerifyCode[];  // E_UNKNOWN_FIELD, E_TYPE_CHANNEL, E_MARK, E_FILTER_VALUE, W_UNGROUNDED, ...
  readonly fixes: readonly Fix[];         // deterministic, applied without a model
  readonly needsModel: boolean;
}

export interface Features {               // all names evidence-backed, all in [0,1]
  readonly grounding: number;             // max evidence for the fields used
  readonly typeCompat: number;            // hard 0/1 from dtype matrix
  readonly rolePrior: number;             // gold-shape prior for (channel, type)
  readonly cueAgreement: number;          // aggregate/filter/sort/mark cues matched
  readonly modelSupport: number;          // 1 / rank if from the model's top-3
  readonly novelty: number;               // 1 - max similarity to already selected
}

export interface Scored { readonly candidate: ChartCandidate; readonly p: number; readonly features: Features }

export interface Selected {
  readonly charts: readonly ChartCandidate[];   // ordered, length <= k, first k scored
  readonly trace: readonly SelectedStep[];
}
```

### 4.4 算法 1：意图接地（`core/intent.ts`）

目的：把"问题说了什么"变成每个列的**证据**，修复 `unused` 138 与 `elsewhere` 167。

1. 规范化问题：小写、保留数字与连字符、去停用词；抽出 n-gram（1–3）与数值/年份/引号串。
2. 列名匹配：`exact-name`（归一化后整串命中）→ 1.0；`token`（列名 token 与问题 token 交集，Jaccard 折算）→ ≤0.8；`value`（问题里出现该列样本值/唯一值串，如 "comedy"）→ ≤0.9；`alias`（别名表：由列名派生，如 `Gross`→`World Gross`/`Local Gross`，词干/复数/下划线拆词）；可选 `embedding`（仅对**列名+问题短语**做余弦，智谱 embedding-3，结果缓存，成本可忽略；429 退避；离线 fallback 走 仓内离线 onnxruntime-node 包（embed-code-node））。
3. 线索抽取：聚合（average/mean→mean，total/sum→sum，count/how many→count，highest/most→max/top-k）；过滤（"in [COMEDY, ACTION]"、"where"、"for [year]"、值命中）；时间/分箱（"by year"、"monthly"、"over time"→bin + line）；图型（trend→line、proportion/percentage→arc、distribution→boxplot、relationship→point；优先级低于类型矩阵）。
4. 歧义检测：多个列同时具有高 grounding 且同角色（如 `World Gross`/`Local Gross`）→ 标 `ambiguous(field_group)`；问题省略主语（"the average author order"）→ 标 `ambiguous(missing_subject)`；"by X" 有多个 X 候选 → 标 `ambiguous(group_by)`。歧义标签用于**选槽**，不直接决定输出。

测试要求：纯词法用例 ≥ 30 个（带连字符列名、单复数、缩写、数值、引号、非英文列名）；embedding 用**真实本地向量或固定缓存**，不用 mock 网络。

### 4.5 算法 2：通道条件字段打分（MetaGround 复刻，`core/rank.ts`）

对每个候选的每个 (channel c, field f)：

```
compat(c, f)   = dtype 矩阵：color ∈ {category}；size/theta ∈ {quantitative}；x ∈ {category,temporal,quantitative}；y ∈ {quantitative}（表驱动，与 dtypes.ts 同源；命中即硬过滤）
rolePrior(c,f) = gold-shape 统计：color 类别 2583/2583、size 定量 156/156、theta 定量 521/521、x 聚合 0/3530 等（census 已入 metrics.json；先验取计数比而非拍脑袋）
ground(f)      = max_{m∈byField[f]} m.score
cue(c,f)       = 问题线索与 f 的匹配（聚合→y、分组→x/color、时间→x bin、值→filter）
score(c,f)     = w1·ground(f) + w2·rolePrior(c,f) + w3·cue(c,f) + w4·usedScore(f) − w5·dupPenalty(c,f)
```

权重 `w` 存 `eval/baseline/nvbench2-gvs-weights.json`，由 `fit-weights.ts` 在 **dev 内部 5 折** 拟合（不碰 test），R506a 冻结。默认初始权重由 R503 探针统计给出（不先验拍数）：例如 w1 取"误选列中未被问题提及的比例"所对应的似然比。

**直接回答 `misplaced` 151**：不给模型"一列一次机会"，而是给每个通道一个**有序候选列表**（top-3），由 `select` 决定谁进前三张图。

### 4.6 算法 3：候选池枚举（`core/pool.ts`）

输入：模型回复的 k 个图表（既有 1 次调用）+ 问题 + schema + `GroundingMap`。输出上限 `POOL_MAX = 24`（常量，测试锁死  ≤ 24 与去重后 ≤ 8 个同签名）。

生成器（每个都是**受控编辑**，不是自由生成；全部零调用）：

| 来源 | 编辑 | 目标桶 |
| --- | --- | --- |
| `model` | 原样保留（含顺序） | 全部 |
| `add-channel` | 对 `y=count` 且问题点名了未用类别列 → 补 `color`（复用 `count-group-color`） | `absent` 9 |
| `replace` | 把一张图的某字段换为同角色下一名接地候选（`x` 类目/时间、`y` 定量、`color` 类目） | `unused` 138 / `elsewhere` 167 |
| `swap` | 同一图内两通道字段互换（仅当两字段都满足目标通道 dtype） | `misplaced` 151 |
| `mirror` | `rect`/`point` 的 x↔y 镜像（**作为候选参与排序**，不再无条件追加） | `elsewhere`/`misplaced` 的转置族 |
| `aggregate` | 按线索改聚合（count→sum/mean，或去掉无依据聚合） | `aggregate` 34 |
| `transform` | 按线索补 filter/bin（值命中→`filter`；"by year"→bin） | `transform` 73 |
| `filter` | 问题值命中未在图中过滤 → 补过滤；或过滤值改为同列值 | `filter` 族 |

去重：`signature = normalize(mark) + sorted(channel:field:agg:bin) + canonical(transform)`。相似度 `sim(a,b) = Jaccard(原子集)`，原子 = `(channel|field|aggregate|filterLiteral)`。

边界：池构建失败（schema 不匹配/解析失败）→ 返回原模型候选（保证不劣于基线）；**永不丢弃模型原候选中被验证通过的**。

### 4.7 算法 4：验证器（`core/verify.ts` + `exec-verify.ts`）

复刻 PMVisAgent 四工具，并借 RL-Text2Vis 的 `I_exec`/`I_intent`：

| 验证器 | 检查 | 失败码 | 确定性修复 |
| --- | --- | --- | --- |
| Schema | mark ∈ `SPEC_MARKS`；encoding 字段都在 schema；aggregate/bin 取值在枚举 | `E_UNKNOWN_FIELD` `E_MARK_UNSUPPORTED` `E_AGG_ILLEGAL` | 丢弃该候选（不修）或按 `replace` 候选替代 |
| Type | 通道-类型矩阵；`theta` 仅 arc；`color` 仅类目；`size` 定量 | `E_TYPE_CHANNEL` | `swap`/`replace` 候选；仍不行则丢弃 |
| Execution | 在 Runner 的 CSV 上用 pandas 执行该候选的分组聚合（`groupby + agg`，过滤先应用）；检查：无异常、行数 ≥1、无全 NaN、类目基数 ≤ 表行数 | `E_EMPTY_RESULT` `E_EXEC_ERROR` `E_DEGENERATE` | 标记扣分；触发 `filter`/`aggregate` 候选；不自动改值 |
| Intent | 每个字段/聚合/过滤都必须有 grounding 证据；无证据字段记 `W_UNGROUNDED` | `W_UNGROUNDED` `W_AGG_UNGROUNDED` `W_FILTER_UNGROUNDED` | 用 grounding 次优替换该字段；`needsModel` 仅在仍无候选可用时为真 |

实现约束：执行验证默认**只读、仅内存**，CSV 上限（行/列）与超时写死；不执行模型代码（与 `eval/text2vis/generate.ts` 的 allowlist 思路一致）。执行结果按 `(tableDigest, signature)` 缓存，单题成本可忽略。

### 4.8 算法 5：F1@K 最优集合选择与排序（`core/rank.ts`）

这是与 r362 负结果的分水岭。目标：在候选池上直接最大化 `E[F1@3]` 的代理：

```
p_i      = sigmoid(b0 + Σ b_j · feature_ij)        # 可校准的命中概率
gain(S)  = Σ_{i∈S} p_i · (1 − max_{j∈S\{i}} sim(i,j))   # 子模覆盖增益（对已选的高度相似候选去重）
S*       = greedy argmax_{i∉S} gain(S ∪ {i}),  |S| ≤ k
order    = 按加入顺序（即边际增益降序）输出前 k 张
```

- **为什么抑制相似**：gold 集合内每条 gold 互不相同；选两张只在过滤字面量上不同的图，第二张的期望命中远低于另一字段的候选。
- **为什么仍是贪心**：子模 + k≤3，贪心近似比 `1−1/e` 且可解释；不需要组合搜索。
- **`p` 的校准**：用 dev 内冻结重放（`replay-pool`）的候选-是否命中标签拟合逻辑回归；输出用 Platt 缩放；R506a 只在 dev 内 5 折。
- **数量**：默认输出 `k=3`（`min(3, 有效候选数)`）；池中只有 1–2 个通过验证时宁少勿滥（precision 分母是实际输出数）。
- **原模型顺序的保底**：模型候选的 `modelSupport` 使"若新候选没有更高边际增益则原序不变"成为测试性质（零回归保障）。

### 4.9 编排与修复循环（`pipeline/gvs.ts`、`repair-loop.ts`）

```
for each question:
  1. payload = buildPrompt(question, schema, rules)                 # 既有提示，不变
  2. reply   = llm(payload)  or  cache(identity)                    # 1 call, content-addressed
  3. parsed  = parseReply(reply)                                    # 既有严格 parser
  4. ground  = grounding(question, schema)                          # L1, 0 call
  5. pool    = enumerate(parsed, question, schema, ground)          # L1, 0 call
  6. for c in pool: v[c] = verifySchemaType(c) + verifyIntent(c, ground)
  7. pool'  = applyDeterministicFixes(pool, v)                      # 确定性修复，0 call
  8. v2[c]  = verifySchemaType(c) again for changed candidates
  9. exec   = verifyExecution(pool', table)  on Runner              # pandas, 0 call, cached
 10. scored = rank(pool', ground, exec, parsed.originRank)
 11. selected = greedySelect(scored, k=3)
 12. if selected empty or (best p < TAU and budget allows): one scoped re-ask (default OFF in R505)
 13. emit selected.charts (ordered) + trace
```

**补调策略（默认关闭，R509 才评估）**：只有当 `verify` 给出 `needsModel` 且该题在 chat 档补调成本 ≤ 预算（每题 ≤1 次、总量 ≤ 5% 的题）才触发；触发率与题目白名单写入 trace，单独报 `calls`/`yuan`。

**Trace（每问题一份，进入 artifact）**：`{qid, model, rules, promptTokens, completionTokens, modelCharts, poolSize, candidateSources:{...}, verdicts, execStatus, selected:[{id,source,p,features}], orderChanged:boolean, calls:int, repairCalls:int}`。这是 RSIV 挖掘（R511）的输入。

### 4.10 强弱模型与 provider 注入

- **同一核心**：`core/*` 与 `pipeline/*` 不感知模型；`RULES_BY_TIER` 继续承载分层规则（chat 带 `ranks`，reasoner 带 `steps`）。
- **推理层收益仍要实测**：R505（chat）过门后才跑 R507（reasoner），两者用同一 `POOL_MAX`/权重/验证器，配对检验；若 reasoner 提升不再 ≥ +2pp，不升级默认。
- **LLM 注入**：沿用 `createHttpProvider`/`ChatMessage`；新增 `--provider deepseek` 只是工厂的一个 key；任何第三方 provider 通过同一 `LlmProvider` 注入，不写死 endpoint。
- **Embedding 注入**：`EmbeddingProvider.embed(texts): Promise<number[][]>`；默认 `zhipu-embedding-3`（env 注入 key，绝不入仓；429 指数退避 + 抖动，上限 3 次）；fallback 仓内离线 onnxruntime-node 包（embed-code-node） 本地 onnx；嵌入缓存键 `sha256(model+text)`，落 `.cache/nvbench2/embeddings`。
- **弱模型（chat）**：池 + 选择器承担更多工作；`maxTokens 900`。**强模型（reasoner）**：`steps` 回答解析成结构化六步（Step2 列/过滤、Step3 变换、Step4 通道、Step5 隐式通道、Step6 隐式变换）并直接作为 `pool` 的先验（`Steps` 已解析则无需额外调用）；`maxTokens 2600`。

### 4.11 成本与 token 控制（可预计、可控制）

| 项 | 现值/设计 | 说明 |
| --- | --- | --- |
| 主调用 | 1 次/题，`temperature 0`，内容寻址缓存 | 不变；未命中的题才付费 |
| chat dev 全量 | ¥1.70–2.82（实测） | R505/R506a 预算各 ≤ ¥3 |
| reasoner dev 全量 | ¥13.80–19.72（实测） | R507a 预算 ≤ ¥25 |
| reasoner test 全量 | ¥14.25–25.43（实测） | R508b 预算 ≤ ¥25 |
| 候选池/验证 | 0 次模型调用 | CPU-only；执行校验秒级 |
| embedding | 仅列名+问题短语（每题 <100 token） | 预计 <¥1/全 dev；429 退避；离线 fallback |
| 补调 | 默认 0；R509 才评估，≤1 次/失败题 | 预算守护 `--max-repair-share 0.05` |
| 单题上限 | chat ¥0.004、reasoner ¥0.03（配置） | 超限拒发（`budget.ts` 已有机制） |

### 4.12 正确性、确定性与防泄漏

- **无 gold 泄漏**：`core` 所有函数的入参类型不含 `golds`（编译期）；测试 `test/nvbench2-gvs-types.test.ts` 断言 `Object.keys` 与类型声明（沿用 `arbitrate.ts` 的做法）。`eval/nvbench2/replay-pool.ts` 允许读 gold 仅用于**事后计分**，与选择器隔离在不同文件，并由测试检查选择器模块不 import judge。
- **不确定性**：temperature 0 仍非确定（实测两次样本 29.50 vs 28.84）；所有读数带配对 bootstrap CI（10,000 次，seed 20261124）；repeat 臂作为仪器分辨率。
- **回归钉死**：新测试锁 —— "模型候选若已是最高边际增益，输出顺序不变"（零回归）；"解析失败时输出原模型候选"；"验证器错误码稳定"；"选择器无 gold 输入"。
- **可回放**：artifact 落盘 `poolSize/verdicts/selected/trace`；内容寻址使重放 ¥0。

### 4.13 与产品的关系

- `packages/chart/src/constraints.ts` 已是产品与 eval 共享层（`count-group-color` 已发货）。GVS 的**打分器与选择器**以 opt-in 形式放在 `packages/chart/src/chart-set.ts`（后续 R510+ 视收益再议），默认产品路径不变；如要进默认，必须另立预注册与产品读数（`ship.ts` 口径）。
- 不承诺"训练免费就能到 81.50"；**产品对外指标以官方协议与现有读数表为准，本文数字均为探索/实验读数，非同协议 SOTA 声明**。

---

## 5. 实现方案（TDD，逐文件）

### 5.1 文件与测试清单

| 轮次 | 文件（新/改） | 职责 | 测试（真实、无 mock） | 覆盖率门 |
| --- | --- | --- | --- | --- |
| R503 | `eval/nvbench2/grounding-probe.ts` | 零调用统计：gold 列被问题提及率、误选列未提及率、按桶可修数 | `test/nvbench2-grounding-probe.test.ts`（真实冻结 fixture） | 100/100/100/100 |
| R503 | `test/fixtures/nvbench2/*`（最小真实样本，非 mock） | 6 张表、10 题、gold 与 artifact 切片 | — | — |
| R504a | `core/types.ts` `core/signature.ts` | 类型与语义签名/相似度 | `test/nvbench2-gvs-types.test.ts` | 100/100/100/100 |
| R504a | `core/intent.ts` | 切词/列提及/值命中/线索/歧义 | `test/nvbench2-intent.test.ts`（≥40 例 + 嵌入缓存路径） | 100/100/100/100 |
| R504a | `core/pool.ts` | 8 类候选生成 + 去重 + 上限 | `test/nvbench2-pool.test.ts` | 100/100/100/100 |
| R504a | `core/verify.ts` | schema/type/mark/agg/filter/grounding 验证 + `Fix` | `test/nvbench2-verify.test.ts` | 100/100/100/100 |
| R504a | `core/rank.ts` | 特征、逻辑回归打分、覆盖贪心、排序 | `test/nvbench2-rank.test.ts`（含零回归性质） | 100/100/100/100 |
| R504b | `replay-pool.ts` | 冻结 artifact 零调用重放 + 分桶报告 + 预注册输出 | `test/nvbench2-replay-pool.test.ts` | 100/100/100/100 |
| R505 | `pipeline/{gvs,repair-loop,trace}.ts` + `arm.ts` 接线 | 编排与 trace | `test/nvbench2-gvs-pipeline.test.ts` | 100/100/100/100 |
| R506a | `fit-weights.ts` | dev 内 5 折拟合与校准 | `test/nvbench2-fit-weights.test.ts` | 100/100/100/100 |
| R509 | `exec-verify.ts` + `exec_worker.py` | pandas 执行校验（Runner） | `test/nvbench2-exec-verify.test.ts` + 真实 worker 用例 | 100/100/100/100 |
| R511 | `mine.ts` | 残差→候选编辑→anchor 检查→受保护记忆 | `test/nvbench2-mine.test.ts` | 100/100/100/100 |

（未实施前，表中路径是**设计目标**，不是已存在文件。）

### 5.2 接口契约（入口与退出码）

- `core` 导出纯函数，不抛网络异常；非法输入返回 `Verdict{ok:false}` 或 `null`，由调用方决定。
- `arm.ts` 新参数：`--pipeline baseline|gvs`、`--pool-max 24`、`--select-k 3`、`--weights <path>`、`--repair-share 0`、`--trace <path>`。默认 `--pipeline baseline` 保持现有读数逐字节可复现；`gvs` 只在新臂上启用。
- `metrics.json` 新增 `arms.gvs`（`dev`/`test`、每臂 `f1/hit/precision/recall`、`poolSize`、`selectedSource` 分布、`orderChanged`、`calls`、`yuan`、`paired` vs shipped）与 `arms.gvs.prereg` 指向预注册文件；不改写既有 `readings`/`test` 字段含义。
- `eval/coverage-ledger.json` 每轮登记新文件（四维 100/100/100/100）；`docs/benchmarks.md` 新增 GVS 小节；`CHANGELOG.md` 记一条。

### 5.3 Runner 工作流

- 复用 `.github/workflows/nvbench2-arm.yml`（paid, dispatch-only）：新增 `pipeline: gvs`、`weights`、`pool_max`、`budget` 输入；产物（predictions、trace、reading JSON）以 artifact 上传；Actions cache 存内容寻址答案与嵌入。
- 新增 `.github/workflows/nvbench2-gvs.yml`（零调用）：`pnpm bench:nvbench2:replay-pool`、`grounding-probe`、`mine`，在 `push` 到路径时跑，输出 artifact 与 PR 摘要。
- 缓存丢失保护：沿用 r397 的 `--only` 补答 + `repair.ts` 合并（97 行补答 ¥2.35 的前例）；每次派发把 reading JSON 提交进 `readings/`，不依赖 cache 存活。
- 429/超时：Provider 层保留 r396 的每尝试 HTTP 截止时间与失败码；Zhipu 嵌入 429 指数退避（base 2s，上限 3 次，抖动 ≤20%），限流持续则切离线 fallback 并记录 `embeddingSource`。

### 5.4 质量门

`quality gates`（typecheck / lint / doc-inventory / layering / exports / gate-parity / config-contract 等 26 条既有命令）+ `test` 全绿 + 覆盖率账本更新 + `git diff` 里不含任何 API key/PAT；`secret` 扫描 1,467 文件既有扫描保持通过。

---

## 6. 预注册与验收标准（每个付费臂派发前写死）

| 项 | 规则 |
| --- | --- |
| 假设与机制 | 写明机制、目标桶、零调用重放的预期增量；一个臂只改一个变量（相对 shipped） |
| dev 门 | 同一 split、同一模型、同一 judge：F1@3 ≥ **+2.0pp**，配对 bootstrap 10,000 次 95% CI 下界 > 0 |
| 翻转检验 | 精确 McNemar（同题 improved/regressed 计数）p < 0.05；improved 必须 > regressed |
| test 门 | 冻结权重后：同机制在 test 751 上 ≥ **+1.0pp** 且 CI 下界 > 0；test 不用于调参 |
| 回归门 | 0 malformed；重复字段数不上升；750/751 全答；已有命中不得因换序丢失而无解释 |
| 形状/成本 | 报告 charts/题、precision、recall 与 CNY；chat 臂 ≤ ¥5，reasoner 臂 ≤ ¥25，超限拒发 |
| 防泄漏 | `core/` 入参无 gold；测试断言；review 检查无 gold 读入路径 |
| 覆盖率/测试 | 新文件四维 100/100/100/100；真实测试无 mock；账本更新 |
| 归档 | reading JSON + trace 进 docs 仓 `readings/<round>/`；三份中文文档同步；CI/Pages 全绿 |

**预注册失败处理**：未过门 → 记入 `closed-levers`（带证据 run id 与原因）并回滚 champion，不派发下一臂；部分过门（如 chat 过、reasoner 未过）→ 记"tier-specific"，保留 chat 层。

---

## 7. 剩余步骤、并行、轮次、时间与成本（CNY）

### 7.1 总表

| 步骤 | 内容 | 并行 | 轮次 | 时间 | CNY（上限） | 依赖 | 验收/产物 |
| --- | --- | --- | ---: | ---: | ---: | --- | --- |
| R502 | 研究/差距/设计/计划入库（本轮） | — | 1 | 30 min | 0 | — | 本文 + 4 个证据 JSON |
| R503 | 零调用可行性探针（提及率/误选率/池上界） | ∥ R504a | 1 | 40 min | 0 | R502 | `grounding-probe.ts` + 500 读数 |
| R504a | 纯函数核心 TDD（types/intent/verify/pool/rank） | ∥ R503 | 1 | 80 min | 0 | R502 | 5 文件 + 5 测试，100/100/100/100 |
| R504b | 冻结 artifact 零调用重放 + 预注册 | ∥ R503 | 1 | 45 min | 0 | R504a | `replay-pool.ts` + 预注册文件 |
| R505 | **首个付费 GVS 臂**：chat dev | ∥ R506a 离线网格 ∥ R507a 提示兼容检查 | 1 | 45 min | ≤3 | R504b | dev chat 读数（门 +2.0pp） |
| R506a | dev 内 5 折拟合权重 + chat dev 复核 | ∥ R505 | 1 | 45 min | ≤3 | R505 | `weights.json` + 读数 |
| R507a | **reasoner dev 臂** | ∥ R508a | 1 | 60 min | ≤22 | R505/R506a | dev reasoner 读数（门 +2.0pp） |
| R508a | chat test 复核（751） | ∥ R507a | 1 | 40 min | ≤4 | R506a | test chat 读数（门 +1.0pp） |
| R508b | reasoner test 复核 + 发货默认晋升 | — | 1 | 60 min | ≤23 | R507a/R508a | test 读数 + metrics/CHANGELOG/benchmarks |
| R509 | 执行+意图验证器、确定性修复、≤1 次/失败题补调（chat dev） | ∥ R510a 准备 | 1 | 75 min | ≤5 | R508b | 验证器臂读数 |
| R510a | reasoner dev+test 验证器臂（仅当 chat 过门） | ∥ R511 | 1 | 60 min | ≤45 | R509 | 读数 |
| R511 | RSIV 式失败轨迹挖掘 + 下一轮预注册 | ∥ R510a | 1 | 45 min | 0 | R508b | `mine.ts` + 候选/关闭记录 |
| R512 | 可选收敛轮：再补一个机制（互补槽位/变换过滤/聚合修复） | ∥ R511 | 2 | 120 min | ≤25 | R510a | 新臂读数（若不达标则关闭） |
| R513 | 收尾归档 + CI/Pages + docs POC 全绿 | — | 1 | 30 min | 0 | R508b/R510a | readings/513 + 三份文档条目 |

### 7.2 并行分组（可并行项）

| 组 | 成员 | 说明 |
| --- | --- | --- |
| G1 | R503 ∥ R504a | 探针与核心互不依赖，皆零调用 |
| G2 | R505 ∥ R506a 离线网格 ∥ R507a 提示兼容检查 | 付费 chat 臂运行时，离线工作同步推进 |
| G3 | R507a ∥ R508a | 不同模型 + 不同 split，可同一时段两个 Runner 作业 |
| G4 | R510a ∥ R511 ∥ R513 草稿 | Runner 的 reasoner 确认与零调用挖掘/文档并行 |

关键路径（最慢链）：R502 → R504a → R504b → R505 → R506a → R507a → R508b → R509 → R510a → R513；G 组并行把墙钟从串行 9–12h 压到约 **6–8h**（全路径）/ **5–6h**（核心路径）。

### 7.3 三条预算路径

| 路径 | 包含 | 轮次 | 墙钟 | CNY | 用途 |
| --- | --- | ---: | ---: | ---: | --- |
| **核心路径（推荐默认）** | R502–R508b + R513 | 10 | 6–8 h | **约 ¥56**（区间 50–65） | 到"GVS 发货 + test 复核"可信读数 |
| 全路径 | R502–R513 | 12 | 9–12 h | **约 ¥130**（区间 95–150） | 加验证器/补调/挖掘/收敛轮 |
| 精简路径 | R502–R507a + R513 | 8 | 5–6 h | **约 ¥29**（25–35） | 仅 dev 证据，**不可发货**（无 test 复核） |

成本锚点（已实测）：chat dev ¥1.70–2.82；chat test ¥1.73–2.85；reasoner dev ¥13.80–19.72；reasoner test ¥14.25–25.43；97 行补答 ¥2.35。**本轮 ¥0**，累计付费记录仍为 **CNY 7.1759**（R505 起新支出按 nvBench 账本逐臂登记）。

### 7.4 关键路径（ASCII）

```
R502 ─┬─ R503 ─────────────┐
      └─ R504a ── R504b ───┴─ R505(chat,¥3) ── R506a(¥3) ─┬─ R507a(reasoner,¥22) ─┬─ R508b(test,¥23) ─┬─ R509(¥5) ── R510a(¥45) ─┐
                                                          └─ R508a(chat test,¥4)  │                   └─ R511(¥0) ────────────┼─ R513 ── 完成
                                                                                 └───────────────────────────────────────────┘
                                                    R512(¥25，可选，仅未达标时) ───────────────────────────────────────────────┘
```

---

## 8. 风险与缓解

| 风险 | 概率/影响 | 缓解 |
| --- | --- | --- |
| 候选池只扩大不排序，重蹈 `schema-enumerate` 覆辙 | 中/高 | 选择器只输出前 k；测试锁"追加无效/重排有效"；离线重放先出"oracle 上界 vs 无 gold 实际"两列数 |
| 权重/dev 过拟合 | 中/高 | 只在 dev 内部 5 折；权重冻结后才碰 test；test 门独立；dev 半折一致性检查 |
| 意图接地对隐晦列名（别名/外文）失效 | 中/中 | 词法→值命中→别名→embedding 四级；R503 先量"纯词法覆盖率"，不足才开 embedding |
| 执行验证在 Runner 上成本/兼容性 | 低/中 | pandas 小表、超时与行数上限、缓存；失败降级为 `unknown` 不扣分 |
| 429/限流导致嵌入或补调失败 | 中/低 | 指数退避 + 抖动；离线 `embed-code-node` fallback；嵌入只做小文本且缓存 |
| 报告 36.54 与 34.92 的 split 混淆 | 中/中 | 所有表强制带 split/model/constraint 三列；ADR-0001 口径；每轮只引同一坐标对的配对差 |
| 推理层提升不再显著（steps 已 near-ceiling for reasoner） | 中/中 | 分层规则已允许 reasoner 不带 `ranks`；若 GVS 在 reasoner 上不增，保留 chat 默认并如实记 negative |
| 把探索读数写成 SOTA | 低/高 | 本文与所有汇报强制"官方协议 / 探索叠加"分列；非同协议不得称 SOTA |

---

## 9. 产品成熟度与 SOTA 声明

- **产品成熟度**：本轮是研究/设计轮，不改变产品发货面（`packages/chart` 默认路径、`arm.ts` 默认 pipeline、所有已发布读数不动）。产品整体仍**未达 100%，不发可发布信号**；`nvBench 2.0` 是 SOTA 轴而非发布门，发布门清单（npm 发布留到最后、浏览器轴等）另行维护。
- **SOTA 声明**：**nl2charts 目前在 nvBench 2.0 上不是 SOTA**。差距表见 §1.3；训练免费最佳（Qwen3-235B-Step 78.62）与 SOTA（Step-Text2Vis 81.50）均非本仓可宣称的坐标；Text2Cypher 官方协议 68.65% 亦非 SOTA（CypherGuard 88.50），探索叠加 96.04% 为非同协议探索读数，不得对外冒充 SOTA。
- **反超路径**：§7 核心路径先把训练免费 harness 做到 42–48（阶段 1）、58.96（阶段 2）；若 plateau 且用户批准 D1，再谈 75–81。**没有 D1/D2，就不承诺 81.50。**

---

## 10. 决策点（需用户确认，默认=不批准）

| 编号 | 问题 | 默认 | 触发条件 | 成本 | 备注 |
| --- | --- | --- | --- | --- | --- |
| D1 | 允许在 nvBench 2.0 训练集上 SFT/Step-DPO（或微调开源 7B）？ | **否**（ADR-0001 本仓不训练） | 训练免费 harness 两轮迭代后仍 <58.96 且预算允许 | GPU 约 ¥300–600（Qwen2.5-7B LoRA SFT 6,377×3 epoch + 750 Step-DPO + vLLM 评），2–3 天，4–6 轮 | 权重置于仓外；需另立 ADR 与许可审查 |
| D2 | 允许加一个更强开源模型（如 Qwen3-235B 服务）作为对照臂，DeepSeek 仍为默认？ | **否**（跨供应商已关闭；用户否决过换供应商） | GVS 收敛后，仅作归因上界臂 | 约 ¥30–80/dev 臂，1 轮 | 只做归因，不改默认 |

**不决也推进**：R503–R510 全部在"不训练、不换供应商"的默认路径内，不依赖 D1/D2。

---

## 11. 证据索引（本轮新增）

| 文件 | 内容 |
| --- | --- |
| `readings/502-nvbench/outcome.json` | 本轮元数据、坐标、已冻结读数、SOTA 表、根因量化、关闭杠杆、累计付费（¥7.1759） |
| `readings/502-nvbench/sota-gap.json` | ceiling 定义、9 行 leader 表、gap 矩阵（竞品/差距/原因/反超/概率）、因果分解、可修上界与到 58.96 的算术 |
| `readings/502-nvbench/mechanisms.json` | 13 条来源（论文/仓库/数据集/Zenodo）逐条：机制、是否训练免费、映射模块、证据、采用方式；不可比清单 |
| `readings/502-nvbench/plan.json` | 14 步计划、并行组、三条预算路径、门禁规则、决策分支、延期项（Cypher round 502） |
| 本文 | 设计主文档：§1 坐标系、§2 研究、§3 根因、§4 GVS 设计、§5 实现、§6 预注册、§7 计划与成本、§8 风险、§9 成熟度/SOTA、§10 决策 |


---

## 12. R503 / R504a 结果与设计修订（round 503，零调用）

**一、已落地文件（主仓，提交 `1d02d25` / 远端 `d193201b`）。** 六个纯函数核心 `eval/nvbench2/core/{types,signature,intent,verify,pool,rank}.ts`（无网络/无时钟/无 gold 导入）与 `eval/nvbench2/grounding-probe.ts`（`pnpm bench:nvbench2:grounding-probe --split dev|test|both --cache <dir> --out <path>`）；5 个核心测试文件（64 测）+ 探针测试（9 测）；8 个新文件四维覆盖 100/100/100/100；覆盖率账本 323 文件。

**二、探针读数（dev / test）。**

| 统计量 | dev | test |
| --- | ---: | ---: |
| 唯一 gold 字段被问题提及 | 47.38%（1,123/2,370） | 45.10%（1,110/2,461） |
| gold 字段编码提及（exact/value、token+、any） | 20.39% / 24.41% / 58.73% | 19.52% / 24.60% / 56.38% |
| 通道接地排序 top-1 / top-3 | 42.46% / 80.58% | 42.54% / 77.69% |
| 未用 schema 列被提及（误报压力） | 21.20%（379/1,788） | 18.65%（435/2,333） |
| gold 编码类型-通道兼容 | 100.00% | 100.00% |
| 线索（有陈述时命中） | 聚合 96.6%、mark 95.9%、分组 222/249、过滤 31/31、分箱 2/39 | 聚合 94.0%、mark 91.6%、分组 212/247、过滤 31/31、分箱 0/19 |

**三、对 §4 设计的 4 条修订（后续实现必须遵守）。**
1. **embedding 接地升为 R505 必需**：词法只覆盖 47.38% 的唯一 gold 字段。新增 `eval/nvbench2/core` 的注入式 `EmbeddingProvider`（列名+问题短语向量化，磁盘缓存键 sha256(model+text)，429 指数退避+抖动，离线 fallback），在 R504c 实现并测试（新文件四维 100/100/100/100）。
2. **`W_UNGROUNDED` 不得自动改写**：21.20% 的未用列被提及，过半 gold 字段词法未命中；只有硬错误 `E_*` 触发确定性修复（replace-field/drop-channel），W 只进入 `features.grounding` 与 `p`。
3. **类型矩阵作硬过滤**：gold 编码 100.00% 兼容，`verify.ts` 的 `E_TYPE_CHANNEL` 不会伤到 gold。
4. **权重保持保守**：§4.5 的初始 `DEFAULT_WEIGHTS` 只作先验，R506a 在 dev 内 5 折拟合后冻结；探针的分箱线索弱（dev 2/39；test 0/19）—— `bin` 线索仅保留作小权重打分信号，`transform` 候选默认关闭，待 R506a 重放定价。

**四、下一步（更新 §7 表）：** R504b（replay-pool + 预注册，∥）与新增 R504c（embedding 接地层，∥，<¥1）→ R505 chat dev 付费臂（≤¥3）→ R506a 权重拟合 ∥ R507a reasoner dev ∥ R508a chat test → R508b reasoner test 晋升 → R509–R513。核心路径仍 10 轮 / 6–8 h / 约 ¥56（50–65）；本轮 ¥0，累计付费 ¥7.1759。


---

## 13. R504b / R504c 结果与下一候选预注册（round 504，零调用）

**一、已落地文件。** `eval/nvbench2/core/semantic.ts`、`eval/nvbench2/embed-grounding.ts`、`eval/nvbench2/replay-gvs.ts`（`pnpm bench:nvbench2:replay-gvs`）；新增/更新测试 `test/nvbench2-{semantic,embed-grounding,replay-gvs,verify}.test.ts`；`eval/nvbench2/core/{types,verify}.ts` 增补 `E_DUPLICATE_FIELD` 与 x/color 无字段聚合拒绝；关闭杠杆 `nvbench2-gvs-default-prior`；预注册 `docs/design/nvbench2-gvs-preregistration.md`。

**二、默认先验重放失败（三份冻结 artifact，零调用，发货约束已应用）：**

| 臂 | 基线 F1@3 | GVS | Δ | CI | hit@3 | precision | 池 oracle |
| --- | ---: | ---: | ---: | --- | --- | --- | ---: |
| chat dev | 31.96% | 30.88% | −1.08pp | [−2.12,−0.07] | 58.13→58.40% | 33.56→32.11% | 62.27% |
| reasoner dev | 35.26% | 33.96% | −1.31pp | [−2.48,−0.17] | 60.27→62.80% | 44.56→38.71% | 65.47% |
| chat test | 33.02% | 31.71% | −1.31pp | [−2.23,−0.41] | 53.53→54.19% | 34.78→33.13% | 58.32% |

**三、机制性修订（后续实现必须遵守）。**
1. **停止规则入选择器**：加入候选 i 仅当校准命中概率 `q_i · (1 − overlap)` 大于该题当前 `F1_current/2`；不再无条件填满 k 槽（F1 期望增益推导：`2(m+q)/(n+1+G) > 2m/(n+G) ⇔ q > m/(n+G)`）。
2. **权重与校准只在 dev 内拟合**（5 折按题），冻结后才允许碰 test；评分的 logistic 输出不得直接当 q。
3. **保留模型图优先**的候选策略（不替换已验证的模型图）与去掉无正权重来源（`swap`/`transform`）作为同轮零调用定价的两个候选。
4. **embedding 只在 Runner 用智谱 `embedding-3`** 评测（本地无 key 时 `hash` 仅作确定性夹具，不能当语义证据）；`NVBENCH2_EMBEDDING=off|hash|zhipu|auto`。


---

## 14. R505 结果与下一候选 `gvs-embedding-refit` 预注册（round 505，零调用）

**一、交付。** `eval/nvbench2/core/policy.ts`（IRLS logistic 拟合、Platt/等渗校准、`q·(1−overlap) > F1_current/2` 停止规则、preserve 名单、JSON 策略校验）、`eval/nvbench2/fit-gvs.ts`（`pnpm bench:nvbench2:fit-gvs`：chat-dev 内 5 折拟合 3,348 行 / 865 正例，dev 两臂定价三名单，冻结后才读一次 chat test）、`replay-gvs.ts --policy` 路径；两新文件四维 100/100/100/100。

**二、读数（零调用，Platt 校准胜出 0.5077 vs 0.5931）。**

| 名单 | chat-dev OOF | reasoner dev | dev 均值 |
| --- | ---: | ---: | ---: |
| full | 31.96→28.52（−3.44pp，CI [−4.65,−2.28]） | 35.26→32.06（−3.20pp，CI [−4.19,−2.22]） | −3.32pp |
| preserve | 31.96→32.39（+0.43pp，CI [0.11,0.78]，p=1.0） | 35.26→35.47（+0.20pp，CI [−0.19,0.64]，p=0.5） | +0.32pp |
| preserve-pruned | 同 preserve | 同 preserve | +0.32pp |

chat test 探索性读数：33.02→33.31（+0.29pp，CI [−0.03,0.66]，不一致 1/2，p=1.0）；形状更干净（chat dev 重复字段 33→10、图表 2,132→2,057；test 重复字段 76→29；0 malformed）。dev 门槛失败 → 关闭 `nvbench2-gvs-fitted-policy`（29/29）。根因：五特征区分度弱（modelSupport +2.51 为唯一正权重，grounding −0.03、rolePrior −7.04），池 oracle 无法靠重排五特征达到。

**三、下一候选预注册（§7）。** `gvs-embedding-refit`：同协议改用智谱 `embedding-3` 接地，在 Runner 上拟合与三名单定价（`NVBENCH2_EMBEDDING=zhipu`，缓存 + 429 退避，< ¥1/split）；门禁不变（reasoner dev ≥+2.0pp、CI 下界 >0、p<0.05；chat-dev OOF ≥0；chat test 探索性 ≥+1.0pp；0 malformed、重复字段不升）；若关闭则转候选侧新特征（分来源校准、schema-角色兼容、问题-图表词法支持），不再调选择器。本轮 **¥0**，累计付费 **¥7.1759**。


---

## 15. R506 结果与下一候选 `gvs-candidate-features` 预注册（round 506，¥0.0171）

**一、交付。** `fit-gvs --embedding` + 嵌入计量、`embed-grounding` 共享模式类型与 `meteringEmbeddingProvider`、仅 dispatch 工作流 `nvbench2-gvs.yml`（冻结 arm 按解压 SHA-256 钉住，只花嵌入 token，上传策略/报告与摘要）；三份含 `samples` 的冻结 arm 以 gzip 永久归档 docs 仓；改动源文件四维 100/100/100/100。

**二、读数（Runner 53061930303，智谱 embedding-3：8 调用 / 8,497 文本 / 34,225 tokens / ¥0.0171）。** 4,203 行、922 正例、5 折，Platt 胜出（0.4657 vs 0.4689）；权重 grounding +0.605、rolePrior −5.429、modelSupport +2.766；池 oracle 64.00% / 66.80% / 59.52%。

| 名单 | chat-dev OOF | reasoner dev | dev 均值 |
| --- | ---: | ---: | ---: |
| full | 31.96→28.68（−3.28pp，CI [−4.51,−2.11]） | 35.26→31.80（−3.46pp，CI [−4.47,−2.47]，p=0.039） | −3.37pp |
| preserve | 31.96→32.60（+0.64pp，CI [0.33,0.99]，p=1.0） | 35.26→35.71（+0.45pp，CI [0.12,0.83]，p=0.5） | +0.55pp |
| preserve-pruned | 同 preserve | 同 preserve | +0.55pp |

探索性 chat test（preserve，只读一次）：33.02→33.37（+0.35pp，CI [0.09,0.63]，p=1.0）。形状：重复字段 33→10（chat dev）、76→20（test），0 malformed。dev 门槛失败 → 关闭 `nvbench2-gvs-embedding-refit`（30/30）。诊断：接地已不再是瓶颈（grounding 转正、oracle +1.7pp），瓶颈在特征表达力（五特征仍无法区分命中与近似命中；编辑族共用一个 0.25 常数）。

**三、下一候选预注册（§10）。** `gvs-candidate-features`：特征向量扩为 12 维——五特征不变 + 五个来源指示变量（sourceSwap/Replace/Aggregate/Transform/Mirror，模型为参照类）+ `questionSupport`（字段名 token 在问题中的覆盖率均值）+ `schemaRoleCompat`（声明类型对通道的偏好度均值）；同数据、同折、同校准选择、同停止规则、同门禁与成本上限（嵌入 < ¥1/split）；若失败则结束当前池上的选择器工作，转候选生成。本轮 **¥0.0171**，累计付费 **¥7.1930**。



## 16. R507 结果与下一步：池选择器工作收束，转向候选生成（round 507，¥0.0171）

**一、结果。** 预注册候选 `gvs-candidate-features` 在 Runner `53068339216` 上完成（embedding-3：8 次调用、8,497 文本、34,225 tokens、¥0.0171）。12 维特征拟合：4,204 行 / 922 正例 / 5 折，Platt 0.4177 胜等渗 0.4518；权重 bias +4.978、grounding −2.221、typeCompat 0.000、rolePrior −8.251、cueAgreement +0.509、modelSupport +1.900、sourceSwap +0.794、sourceReplace −1.314、sourceAggregate −1.738、sourceTransform −8.014、sourceMirror 0.000、questionSupport +2.267、schemaRoleCompat +0.501。

| 名单 | chat-dev OOF | reasoner dev | 均值 |
| --- | ---: | ---: | ---: |
| full | 31.96→30.66（−1.30pp，CI [−2.52,−0.10]） | 35.26→34.46（−0.81pp，CI [−1.76,+0.12]） | −1.05pp |
| preserve | 31.96→32.43（+0.47pp，CI [0.11,0.86]，p=1.0） | 35.26→35.97（+0.71pp，CI [0.20,1.26]，p=0.5） | +0.59pp |
| preserve-pruned | 同 preserve（modelSupport +1.900>0） | 同 preserve | +0.59pp |

探索性 chat test（preserve，只读一次）：33.02→33.34（+0.32pp，CI [−0.08,+0.79]，p=1.0）。形状：重复字段 33→10（chat dev）、76→20（test），0 malformed；池 oracle 64.00% / 66.80% / 59.52% 不变。dev 门槛（reasoner dev ≥ +2.0pp 且 CI 下界 > 0、p < 0.05）失败 → 关闭 `nvbench2-gvs-candidate-features`（31/31）。另外记录一处可复现性注意事项：池候选数相对上轮 ±1 漂移而命中数不变（托管嵌入浮点非逐位稳定，个别提及位于语义地板附近）。

**二、诊断。** 新特征方向正确（questionSupport +2.27、schemaRoleCompat +0.50、sourceSwap +0.79 均为正；dev 两臂 CI 下界均 > 0），但增益只有 0.5–0.7pp 量级：选择只能从池里挑，池 oracle 仅 64.0%/66.8%/59.5%，多数金标图表从未进入候选池；同时 `rolePrior`（−8.25）与 `transform`（−8.01）负权重说明当前池内的编辑候选命中率仍低。**继续在现有池上重打分已无空间，结束该方向。**

**三、下一步（不含 D1）。** ① R508：把首批 harness 入口（`text2vis/judge.ts` 端点表、`nvbench2/arm.ts` 默认模型）迁到 `eval/providers.ts` 配置化接缝，清零基线债务；同时完成候选生成预注册（新编辑族：多字段/binned/transform/filter/aggregate 组合；执行反馈闭环）并用冻结 dev 做零调用 oracle 增益测量。② R509：候选生成原型 ∥ 竞品机制源码对照（Step-Text2Vis、nvAgent、MetaGround、RSIV），只在 oracle 增益明确后进入付费臂。③ R510：按预注册门禁跑付费 dev 臂（≤¥5），过门再确认 reasoner test。本轮 **¥0.0171**，累计付费 **¥7.2102**。


## 17. R508 结果与下一步：接缝覆盖全部 harness 入口，`coerce` 编辑族把池 oracle 抬高 +2.0pp（round 508，¥0）

**一、本轮做了什么（零调用，两条线并行）。**

1. **R508a 供应商接缝第二半。** `eval/providers.ts` 现在同时持有三类数据记录：嵌入 profile、聊天 profile（`LlmProfile`：baseUrl / model / 有序凭据变量，内建 `deepseek`，`registerLlmProfile` / `llmTargetFromEnv` / `llmApiKeyEnvs` / `defaultLlmModel` / `secondaryLlmKey`）与视觉判分端点（`JudgeEndpoint` 迁入，`judge.ts` 原样再导出，`registerJudgeEndpoint` 使 `--endpoint <name>` 可解析到仓里从未发行过的视觉模型）。五个 harness 文件改经该缝：`eval/text2vis/judge.ts`（5 处）、`llm.ts`（6）、`generate.ts`（4）、`repair.ts`（3）、`eval/nvbench2/arm.ts`（1）。`tools/check-provider-seams.mjs` 改为「按文件名豁免接缝文件」（`SEAM_FILES`），因为基线可以涨、接缝文件本来就该装下全部 vendor 记录；门禁另外打印接缝自身的字面量数（19）。旧基线 42 文件 / 148 处 → **36 文件 / 121 处**。`test/provider-seams-llm.test.ts` 逐字节锁定每个迁移后的解析目标（`generate.ts` 保留更早的根 url 常量 `LLM_LEGACY_ROOT_URL`，不「顺手修正」为 `/v1`）。设计文档：`docs/design/provider-seam.md`。

2. **R508b `coerce` 编辑族。** 对 chat-dev 未进池的 285 题做零调用诊断：44 题的 gold 与某个模型预测**只差 filter**，其中 42 题是 `oneOf`；gold 写数字的地方模型写的是数字字符串（`{"oneOf":["9","15","5"]}` 对 `{"oneOf":[9,15,5]}`）。`core/pool.ts` 新增 `coerce`：解析 `oneOf` 成员与 `equal/lt/lte/gt/gte` 阈值里的数字字符串，并**与所有候选组合**（14 题里有 4 题要「add-channel + coerce」的组合才命中）；`CANDIDATE_SOURCES` 增加 `coerce`，特征向量不变。

**二、读数（词法接地，冻结 arm，零付费调用）。**

| 读数 | chat-dev | reasoner-dev |
| --- | ---: | ---: |
| 池 oracle 前 / 后 | 62.27% / **64.27%** | 65.47% / **66.40%** |
| 冻结 preserve 策略 F1@3 前 / 后 | 32.45% / 32.45% | 35.97% / 35.97% |
| 作为确定性后处理（已应用发货约束）前 / 后 | 31.96% / **32.35%（+0.39pp）** | 35.26% / **35.50%（+0.23pp）** |

冻结的 `preserveModelOrder` 策略**永远不会选中** coerce 候选：verified 的模型图先占满三槽。同一条规则若改为对模型自身输出的确定性规范化（`withConstraints` 所在的位置），读 **+0.39pp / +0.23pp**，零模型调用。

**三、预注册（R509，先做零调用的）。**

| 候选 | 机制 | 成本上限 | 门禁 |
| --- | --- | ---: | --- |
| `coerce-constraint` | 把 coerce 提升为随 `count-group-color` 一起发货的闭式约束 | ¥0 | 两个 dev 臂 F1@3 均严格高于已约束基线且配对 CI 下界 > 0、无臂回归、0 malformed、重复字段不升 |
| `coerce-pool-refit` | 新增 `sourceCoerce` 指示（13→14 权重）后用 `embedding: zhipu` 重拟合、重定价三名单 | ≤¥0.05（仅嵌入） | 沿用 R507 dev 门槛（reasoner dev ≥ +2.0pp、CI 下界 > 0、McNemar p < 0.05） |

先做更便宜的 `coerce-constraint`；过门则并入 `SHIPPED_CHART_CONSTRAINTS` 并重算所有已记录基线。本轮 **¥0**，累计付费 **¥7.2102**。产品成熟度未变（非 100%，无可发布信号）；nvBench 2.0 仍非 SOTA（Step-Text2Vis 81.50；GPT-4o prompting 58.96）。


## 18. R509 结果与下一步：`coerce-constraint` 在已约束基线上未过配对区间门槛（关闭，¥0）；`sourceCoerce` 特征已实现并派发 Runner

**一、本轮做了什么（零调用为主，两条线并行）。**

1. **R509a `coerce-constraint` 与既有约束对账。** 该候选并非新规则：`packages/chart/src/constraints.ts` 早在 R391 就把 `filter-literal-coercion` 注册为闭式约束（当时按原始回复基线定价 +0.28/+0.14/+0.29/+0.10pp，低于 +2.0pp 门槛，未发货、可按 id 调用）。R509 直接测量这个已注册实现，不新增第二条规则；`eval/nvbench2/core/pool.ts` 的 `coerce` 编辑族改为从产品模块导入 `filterLiteralCoercion`（**一条规则、一份实现**），在三份冻结 arm 上两者产出完全一致的图表（改写 90 / 43 / 43，零差异）。

2. **R509b 调查工具支持「已约束基线」。** `eval/nvbench2/constraints.ts` 新增 `--base`（`none` 默认／`shipped`／逗号分隔的已注册 id 列表）：先对每条预测应用基线约束、再应用候选，`CandidateSurvey` 记录 `baseConstraints`。这样「同时需要两个编辑」的问题在基线上是 miss、在臂上是 hit，才是产品臂真实改变的比较。

3. **R510a `sourceCoerce` 指示特征。** `Features`/`Weights` 由 12 特征 / 13 权重扩为 **13 特征 / 14 权重**（`sourceCoerce`，bias + 12 特征 + 该指示）；`DEFAULT_WEIGHTS` 取 0；策略 JSON 读取对 R510 之前的文件将 `sourceCoerce` 置 0；测试覆盖六个编辑族的指示互斥、加权 logit 项、合成信号拟合为正权、旧策略兼容。已推送并在 Runner 派发 `nvbench2-gvs.yml`（run `53074911137`，`embedding: zhipu`，folds 5，resamples 10000，seed 20270101，成本上限 ¥0.05），结果待读。

**二、`coerce-constraint` 读数（基线 = `SHIPPED_CHART_CONSTRAINTS = ['count-group-color']`，三份冻结 arm，配对 bootstrap 10,000 次，seed 20261124）。**

| 冻结 arm | n | 基线 F1@3 | 臂 F1@3 | delta | 配对 95% CI | q+ / q− | 改写 | 形状 |
| --- | ---: | ---: | ---: | ---: | --- | --- | ---: | --- |
| `deepseek-chat` dev | 750 | 31.96% | 32.35% | +0.39pp | **[−0.02, 0.79]** | 12 / 1 | 90 | 2,613 图，0 malformed，重复字段 47（不变） |
| `deepseek-reasoner` dev | 750 | 35.26% | 35.50% | +0.23pp | **[−0.18, 0.63]** | 6 / 1 | 43 | 1,961 图，0 malformed，重复字段 0（不变） |
| `deepseek-chat` test（探索性） | 751 | 33.02% | 33.37% | +0.36pp | [0.10, 0.69] | 6 / 0 | 43 | 2,124 图，0 malformed，重复字段 76（不变） |

两 dev 臂均严格上升且形状门槛全部满足（图数不变、0 malformed、重复字段不升），但**配对 95% 区间下界 < 0（−0.02 / −0.18），未过预注册门禁**；该下界非种子偶然（seed 1–5：chat-dev −0.03..−0.01、reasoner-dev −0.20..−0.17；100,000 次重采样 −0.03 / −0.18）。探索性 chat-test 分离（+0.36pp）不能覆盖 dev 门禁失败。**结论：不晋升**，`SHIPPED_CHART_CONSTRAINTS` 仍为 `['count-group-color']`，`filter-literal-coercion` 保持已注册可按 id 调用，**所有已记录基线不变**。

**三、测试与门禁。** 全量套件 **577 文件 / 14,586 测通过**（38 跳过）；eval 覆盖率 **99.72% 行 / 99.72% 语句 / 99.93% 函数 / 98.88% 分支**，账本 329 文件；`eval/nvbench2/constraints.ts`、`core/{types,rank,policy,pool}.ts` 四维 100/100/100/100；本地通过 typecheck、build、`gate:exports`（1,311）、`gate:provider-seams`（36/121，self-test）、`gate:layering`、`gate:changelog`（至 509）、`gate:doc-inventory`、`gate:eval-coverage`。

**四、下一步。** R510：读 Runner `53074911137` 重拟合结果，按 R507 同门禁（reasoner dev ≥ +2.0pp、CI 下界 > 0、McNemar p < 0.05）判过门/登记关闭；R511：过门则 reasoner test 确认并晋升，否则关闭登记，随后产品成熟度/发布门（npm 发布最后）。本轮 **¥0**，累计付费 **¥7.2102**（Runner 嵌入花费待结果回执后登记，上限 ¥0.05）。产品成熟度未变（非 100%，无可发布信号）；nl2charts 在 nvBench 2.0 仍非 SOTA（Step-Text2Vis 81.50；GPT-4o prompting 58.96）。


## 19. R510 结果与下一步：`coerce-pool-refit` 抬升池 oracle 但 preserve 策略不选 coerce 候选（门禁失败，关闭 32/32，¥0.0171）

**一、本轮做了什么。** ① `Features`/`Weights` 增加 `sourceCoerce`（13 特征 / 14 权重含 bias），`DEFAULT_WEIGHTS` 取 0，R510 前冻结策略默认 0；测试覆盖六族指示互斥、加权 logit、合成正权拟合与旧策略读取。② 在 Runner 派发 `nvbench2-gvs.yml` run `53074911137`（`embedding: zhipu`，folds 5，resamples 10000，seed 20270101，三份 SHA-256 钉住冻结 arm）：嵌入花费 **8 次调用 / 8,497 文本 / 34,225 tokens / ¥0.0171**（与 R506/R507 完全一致）。③ 按预注册门禁判读并登记关闭 `coerce-pool-refit`（`closed-levers.json` 32/32），同步 `eval/prearms/designs.json` 证据哈希。

**二、读数（冻结 chat-dev 拟合臂 4,323 行 / 942 正例；Platt 0.4176 胜等渗 0.4632；goldPrior 3）。** 14 权重：bias +4.949、grounding −2.318、typeCompat 0.000、rolePrior −8.247、cueAgreement +0.507、modelSupport +1.882、sourceSwap +0.804、sourceReplace −1.308、sourceAggregate −1.735、sourceTransform −8.032、sourceMirror 0、**sourceCoerce −0.260**、questionSupport +2.374、schemaRoleCompat +0.527。

| 名单 | chat-dev OOF | reasoner dev | dev 均值 |
| --- | ---: | ---: | ---: |
| full | 31.96→30.67（−1.29pp，CI [−2.50,−0.09]，不一致 25/1，p<0.001） | 35.26→34.42（−0.84pp，CI [−1.80,+0.09]，不一致 7/2，p=0.180） | −1.07pp |
| preserve | 31.96→32.43（+0.47pp，CI [0.11,0.86]，不一致 1/1，p=1.0） | 35.26→35.97（+0.71pp，CI [0.20,1.26]，不一致 0/2，p=0.5） | +0.59pp |
| preserve-pruned | 同 preserve（modelSupport +1.882>0） | 同 preserve | +0.59pp |

探索性 chat test（preserve，只读一次）：33.02→33.34（+0.32pp，CI [−0.08,+0.79]，不一致 1/1，p=1.0）。形状：重复字段 33→10（chat dev）、76→20（test），0 malformed；输出图 2,060（dev）/ 2,060（test），基线 2,132 / 2,124。**池 oracle 因 coerce 族抬升到 66.00% dev（495/7,942）与 60.85% test（457/7,474）**（前一档 64.00% / 59.52%），但 preserve 策略 dev 来源为 model 1,604、swap 69、replace 3：**一个 coerce 候选都没选**（`sourceCoerce` 权重为负 −0.260），因此所有 preserve 读数与 R507 完全一致。

**三、裁定。** 预注册门禁失败（reasoner dev +0.71pp < +2.0pp 且 McNemar p=0.5 ≥ 0.05；探索性 test +0.32pp < +1.0pp）→ 关闭 `coerce-pool-refit`，champion 不变；当前池上的选择器工作再次收束。池 oracle 的 +2.00pp / +1.33pp 说明**候选生成仍有真实空间，瓶颈是选择器不愿把编辑候选放进三槽**；下一步候选方向为「允许编辑候选的名单（预先冻结样本顺序）」或新候选生成（新编辑族/执行反馈），先预注册再花费。本轮 **¥0.0171**，累计付费 **¥7.2273**；已发布读数冻结；产品成熟度未变（非 100%，无可发布信号）；nvBench 2.0 仍非 SOTA（Step-Text2Vis 81.50；GPT-4o prompting 58.96；我方 chat dev 32.35 / test 33.37、reasoner dev 35.50 / test 36.54——后两者为约束后读数，champion 不晋升）。


## 20. R511 结果与下一步：接缝接管全部 eval harness（36/121→12/48，关键顺序三档逐字节保持）；零调用诊断确认 axis-strict 是当前最大候选生成杠杆（¥0）

**一、本轮做了什么。** ① `eval/providers.ts` 新增 `defaultLlmBaseUrl()`、`LlmKeyOrder`（`preferred`/`vendorFirst`/`vendorOrProduct`）与 `LEGACY_LLM_KEY_ORDERS`、`keyEnvsOf(profile, order)`、`llmTargetFromEnv(env, { profile?, model?, baseUrl?, keyOrder? })`、`llmKeyHint(keyOrder)`；`llmTargetFromEnv` 的解析顺序逐字节保持各 arm 旧行为（`model = options.model ?? LLM_MODEL ?? profile.model`、`baseUrl = LLM_BASE_URL ?? options.baseUrl ?? profile.baseUrl`、apiKey 取顺序中第一个「已定义」变量，空串算已定义，与旧 `??` 链一致）。② 24 个 eval harness 迁入接缝：`eval/graph/*` 8 件、`eval/bird/{catalog-arm,grain-arm,predicate-arm,produce-run,stability,run}`、`eval/preflight.ts`、`eval/multi-turn-arm.ts` 与 `eval/multi-turn-ceiling.ts`、`eval/wikisql/ask.ts`、`eval/text2sparql/{arm,emptyTurn}.ts`、`eval/adversarial/run.ts`、`eval/live/run.ts`、`eval/semantic-bench.ts`、`eval/present/run.ts`。③ 接缝基线单向棘轮收紧：**36 文件 / 121 处 → 12 文件 / 48 处**（接缝自身 19→21 处 profile 数据）。④ 测试：`test/provider-seams-llm.test.ts` 新增 3 测（默认 base url 等于记录值、三档 keyHint 文案、三档 keyOrder 对 `DEEPSEEK_API_KEY`/`LLM_API_KEY`/`NL2CHARTS_API_KEY` 的解析顺序），`test/live-run.test.ts` 断言改为接缝渲染的 `DEEPSEEK_API_KEY or LLM_API_KEY is required`。⑤ 全量 eval 577 文件 / 14,589 测通过（38 跳过），eval 覆盖率 99.72 / 98.88 / 99.93 / 99.72，账本 329 文件；typecheck、`gate:provider-seams`（12/48）、`gate:layering`（0 违规）通过。

**二、剩余 12 个 legacy 文件的性质。** 均为数据/文档而非 harness 臂：价格与账单表（`eval/price.ts`、`eval/bird/spend.ts`）、历史测量记录（`eval/bird/{freshness,prereg,slice-freeze,slice-rebucket}.ts`、`eval/text2vis/prior.ts`）、占位探针（`eval/bird/deepeye-probe.ts`）、CLI 参数默认值（`eval/bird/microglia-live.ts`）、产品端环境变量清单（`packages/cli/src/{main,ask}.ts`、`eval/ux/live.ts`）。基线对它们仍是只降不升。

**三、零调用诊断（本轮最重要的发现）。** ① **池 oracle 的「命中率 ≠ 可实现 F1@3」**：R510 的 66.00% dev 是命中率；以贪心 3 槽完美选择复算，可实现 F1@3 上限只有 **chat-dev 49.37% / reasoner-dev 49.96%**。② 小族增益都很小：值过滤 +3/+1 题、sort +2/+2、timeUnit 0、trim 0；池上限 24/60/120/300 在旧池上完全无差（cap 未绑定）；多步编辑深度 1/2/3 命中率不变（抽样 150 题 62.67%）。③ **axis-strict 编辑族**——对候选图每个已编码通道，用 `compatible(channel, schema.types[col])` 兼容的全部 schema 列替换当前字段（不要求问题提及该列）：chat-dev 命中率 64.27→**67.47%**、可实现 oracle F1@3 49.37→**53.83%**、gold 覆盖率 40.50→45.33%、平均候选 8.0→29.4；reasoner-dev 66.40→**69.60%**、49.96→**55.14%**、40.50→46.27%、6.6→25.0。作用域对照：仅在模型原图上做 axis 也能到 chat-dev 67.20% / 53.35%（avg 18.1）；对全池候选做略好（67.47% / 53.83%）。容量敏感性：总池 cap 24/32/48/64/128 对应 chat-dev 可实现 F1@3 52.90 / 53.17 / 53.74 / 53.83 / 53.83 → **cap 64 即吃满收益**。

**四、竞品源码核查。** 确认可获取：`HKUSTDial/nvBench-2.0`（官方，31★，顶层 `code/{data_synthesis_pipeline,evaluation,model_finetune,prompt_experiment}`）、`geliang0114/nvAgent`（21★，Processor→Composer→Validator 执行反馈，Validator 生成并运行 matplotlib Python，检查器含 chart/order(readability)/scale_and_ticks/layout 等）、`vis-nlp/RL-Text2Vis`（5★）。未检索到 MetaGround / RSIV-Harness / DeepVIS / PMVis 仓库，记为不可得。

**五、下一步。** R512：把 axis-strict 正式化为 `core/pool.ts` 的 `axis` 族并新增 `sourceAxis` 指示（14 特征 / 15 权重，旧策略默认 0），`POOL_MAX` 由 24 提到 64；零调用先经 `replay-gvs` 定价，按预注册门禁决定是否派发 Runner 付费重拟合（`embedding: zhipu`，≤¥0.05）。本轮 **¥0**，累计付费 **¥7.2273**；产品成熟度未变（非 100%，无可发布信号）；nvBench 2.0 仍非 SOTA（Step-Text2Vis 81.50、GPT-4o prompting 58.96；我方 champion chat dev 31.96 / test 33.02、reasoner dev 34.92 / test 36.54）。


## 21. R512/R513 结果与下一步：axis 族把可实现上限抬高 4.5–5.2pp，但拟合发散修复后重拟合仍只 +0.70pp，`axis-pool-refit` 关闭（33/33，两轮费用 ¥0.0342）

**一、R512 实现（axis 编辑族）。** `core/pool.ts` 新增 `axisVariants` 与 `axis` 候选来源：对每个已入池候选（模型原图、已做过接地编辑的图、以及它们的 coerce 孪生）的每个已编码通道，用通道兼容的全部其他 schema 列替换 field（x/y 开放、theta/size 仅 quantitative、color 仅 category），不要求问题提及；种子快照在 axis 循环前取，故只做一层组合、不递归；每个 axis 候选同样经 `pushEdited` 获得 coerce 孪生。`CANDIDATE_SOURCES` 加 `axis`；`Features`/`Weights` 加 `sourceAxis`（**14 特征 / 15 权重含 bias**，`DEFAULT_WEIGHTS.sourceAxis = 0`，`weightsFromJson` 的 `optionalWeight` 让 R512 前冻结策略读 0）；`POOL_MAX` 24→**64**（测得饱和点：cap 24/32/48/64/128 的 chat-dev 可实现 oracle F1@3 为 52.90/53.17/53.74/53.83/53.83）。

**二、零调用读数（dev，冻结 arm，词法接地）。**

| 读数 | chat-dev 旧池 | chat-dev + axis | reasoner-dev 旧池 | reasoner-dev + axis |
| --- | ---: | ---: | ---: | ---: |
| 池命中率 | 64.27% | **67.47%**（+3.20pp） | 66.40% | **69.60%**（+3.20pp） |
| 可实现 oracle F1@3 | 49.37% | **53.83%**（+4.46pp） | 49.96% | **55.14%**（+5.18pp） |
| gold 覆盖率 | 40.50% | 45.33% | 40.50% | 46.27% |
| 平均候选数 | 8.0 | 29.4 | 6.6 | 25.0 |
| 冻结 R510 策略（`dropSources: ['axis']`） | 32.45% | 32.44%（−0.01pp） | 35.97% | 35.85%（−0.12pp） |

**三、首次 Runner 拟合无效与根因修复（R513）。** 首次派发 run `53081810429`（`embedding: zhipu`，folds 5，resamples 10000，seed 20270101）虽然成功，但拟合权重达 5.2e8（bias −358,734,710、grounding +99,949、`sourceAxis` −523,023），惩罚损失 5.11e11（最优点约 2.60e3）——不可用，保留为 `fit-report-diverged.json`。零调用定位：axis 池共 12,396 行 / 1,131 正例、特征组合近可分，完整 Newton 步一步冲进尾区、Hessian 近奇异后不回头。修复：`core/policy.ts` 保持同一目标（bias 不惩罚、斜率 ridge 1e-3、50 轮）并对每步沿 2^-k（k=0..20）固定网格回退、取惩罚损失最低的试探点；新增 2 测（确定性近可分生成器此前 max|w|≈5e8，现 <100 且分数有限；矛盾标签夹具保持零斜率）。本地词法接地复算：OOF Platt log-loss 0.3153→0.2246，preserve 均值 −0.52pp→+0.62pp。

**四、有效读数（同候选同门禁重派 run `53082394887`）。** 12,396 行 / 1,131 正例；Platt 0.2159 胜等渗 0.2266；15 权重：bias +5.773、grounding −1.932、typeCompat 0、rolePrior −8.605、cueAgreement +0.057、modelSupport +1.862、sourceSwap +0.634、sourceReplace −1.356、sourceAggregate −1.733、sourceTransform −8.009、sourceMirror 0、sourceCoerce −1.274、questionSupport +2.419、schemaRoleCompat +0.282、**sourceAxis −2.452**。嵌入两轮各 8 次调用 / 8,497 文本 / 34,225 tokens / ¥0.0171，合计 ¥0.0342。

| 名单 | chat-dev OOF | reasoner dev | dev 均值 |
| --- | --- | --- | ---: |
| full | 31.96→30.63（−1.33pp，CI [−2.55,−0.12]，不一致 26/2，p<0.001） | 35.26→34.24（−1.02pp，CI [−2.00,−0.06]，不一致 9/3，p=0.146） | −1.17pp |
| preserve | 31.96→32.49（+0.53pp，CI [0.16,0.93]，不一致 1/2，p=1.0） | 35.26→35.96（+0.70pp，CI [0.20,1.25]，不一致 0/3，p=0.25） | +0.62pp |
| preserve-pruned | 同 preserve（modelSupport +1.862>0） | 同 preserve | +0.62pp |

探索性 chat test（只读一次）：33.02→33.37（+0.35pp，CI [−0.05,+0.81]，不一致 1/2，p=1.0）。形状：重复字段 33→9（chat dev）/76→16（test），0 malformed，图数 2,062 / 2,060（基线 2,132 / 2,124）。preserve 来源 chat-dev：model 1,604、swap 72、axis 6、replace 2；reasoner-dev：model 1,169、swap 134、axis 14、replace 5——`sourceAxis` 权重为负（−2.452），选择器仍只取 6/14 个 axis 候选。

**五、裁定。** 预注册门禁失败（reasoner dev +0.70pp < +2.0pp，McNemar p=0.25；探索性 test +0.35pp < +1.0pp）→ 关闭 `nvbench2-gvs-axis-refit`（`closed-levers.json` 33/33），champion 与全部基线不变。axis 族保留为候选生成基础设施（可实现上限已抬高 4.5–5.2pp），但**候选族若没有能被选择器正确定价的信号，抬高的上限不可兑现**。本轮合计 **¥0.0342**，累计付费 **¥7.2615**；产品成熟度未变（非 100%，无可发布信号，npm 发布由业主决定且本轮不发布）；nvBench 2.0 仍非 SOTA（Step-Text2Vis 81.50、GPT-4o prompting 58.96；我方 champion chat dev 31.96 / test 33.02、reasoner dev 34.92 / test 36.54；可实现 oracle F1@3 已由 49.37/49.96 升到 53.83/55.14）。下一步 R514：产品成熟度/发布门复核（浏览器轴优先，不发布 npm）+ 竞品 Harness 公平实测（nvAgent 执行反馈机制，固定 DeepSeek 协议）。

## 22. R514 结果与下一步：产品/发布门复核（100%，十一包 1.1.1 均已在 npm，本轮不发布）∥ nvAgent 执行反馈机制源码审计与零调用定价（候选登记，¥0）

**一、产品成熟度与发布门复核（浏览器/平台轴优先）。** 在父提交 `094fc82c`（CI `quality gates` success）复核：十一包同版本 1.1.1 且 npm 上 11/11 均为 1.1.1（业主已发 1.0.0 / 1.1.0 / 1.1.1；本轮不发布、不打 tag）。`pnpm gate:npm-publish` 11 包 / 11 规则通过且自测通过；`pnpm gate:platform` PLT1–PLT7 通过（7/7 变异自测）；`pnpm typecheck` 通过；全量套件 578 文件 / 14,614 通过 | 38 跳过；eval 覆盖率 99.73 / 98.88 / 99.93 / 99.73（账本 330 文件，新探针四维 100）。**口径对账**：R502–R513 的「非 100%，无可发布信号」是研究轮范围说明（未改产品面），并非产品完成度下降；R476 已把 Wave 7 收口在 100% 并给出 ready-to-publish，业主 1.1.0 / 1.1.1 发布的正是同一十一包树——产品成熟度重新记为 **100% / ready-to-publish**，本轮不做任何发布动作。

**二、nvAgent 源码审计。** 锁定 `geliang0114/nvAgent` 提交 `a37209e6`（arXiv:2502.05036）：Processor → Composer → Validator；Validator 把 VQL 译为 matplotlib 代码并**执行**，`_is_need_refine` 只认非警告类运行错误（过滤四类已知 warning），随后 `_refine_vql` 带错误文本重写 VQL，最多 `MAX_ROUND=3` 轮。其语料是 VisEval（matplotlib + VLM 判图），与 nvBench 2.0（Vega-Lite 片段 F1@3）不可同榜；可迁移的是「验证器触发 + 修复轮」。

**三、零调用定价（`eval/nvbench2/feedback-probe.ts`，15 测，四维 100）。** 在 chat-dev / reasoner-dev 冻结臂 top-3 预测上运行 `verifyChart`：

| 量 | chat-dev | reasoner-dev |
| --- | ---: | ---: |
| 命中 / 未命中 | 391 / 359 | 426 / 324 |
| 硬错 / 仅警告 / 干净 / 不可解析 | 497 / 923 / 712 / 0 | 428 / 627 / 557 / 0 |
| `anyHard` 触发（命中 / 未命中；未命中 pp） | 106 / 108（14.40pp） | 103 / 74（9.87pp） |
| `allHard` | 80 / 59（7.87pp） | 91 / 45（6.00pp） |
| `anyCode` | 324 / 302（40.27pp） | 277 / 199（26.53pp） |
| 确定性验证器修复（可修 → 救回） | 283 → 4（0.53pp） | 178 → 5（0.67pp） |
| 无任何验证器码的未命中 | 55（7.33pp） | 113（15.07pp） |

硬错触发几乎按命中与未命中 1:1 开火（106 vs 108；103 vs 74），警告以 `W_UNGROUNDED` 为主（1,228 / 911）且 GVS 已定价，逐字修复只救回 4 / 5 题，55 / 113 未命中完全无码可见。唯一高于 +2.0pp 门的上界是硬错修复可达面：108 / 74 题。

**四、候选登记。** `eval/prearms/designs.json` 新增 `nvagent-validator-feedback`（别名 `nvagent-feedback-repair`、`validator-feedback-repair`）：`ready-for-approval`（批准位全 false），零调用上界 108 净胜；成本基准取冻结 chat 臂账单（¥2.826358 × 214/750 → 投影 ¥0.8065，上限 ¥1.21；reasoner 投影 ¥4.65 / 上限 ¥6.98）；登记表现 7 候选 / 1 就绪 / 0 可派发 → awaiting-approval。指南 `docs/guide/83-nvagent-validator-audit.md`。

**五、裁定与下一步。** 本轮 **¥0**，累计付费 **¥7.2615**；无派发、无默认或已发布读数变更。R515：在剩余 ¥0–10 预算内决定是否按书面门禁 chat-first 派发该候选（上限 ¥1.21），过门则推进否则关闭；否则转 R516 收尾。nvBench 2.0 仍非 SOTA（Step-Text2Vis 81.50、GPT-4o prompting 58.96；我方 champion chat dev 31.96 / test 33.02、reasoner dev 34.92 / test 36.54）。

## 23. R515 结果与下一步：`nvagent-validator-feedback` 修复臂 chat-first 派发 Runner 实测，门禁全败关闭（第 34 个封闭杠杆，¥0.2426）

**一、实现（TDD，零调用干跑先绿）。** 新模块 `eval/nvbench2/feedback-repair.ts`（四维 100/100/100/100）在冻结 chat-dev artifact 的 top-3 预测上运行 `verifyChart`：**第一个硬错**（`!verdict.ok`）即触发（`W_*` 不触发、非图对象跳过），每题**仅一次**修复调用；system 为冻结臂自身指令（`buildSpecPrompt(row, types, 1, rules)`，`rules` 由 artifact 携带），user 尾附被拒图 JSON + 校验码 + 每码一句 `REPAIR_NOTES` + 要求只回一个恰好 1 张图的 JSON 数组；解析 `parseSpecs(reply, 1)[0]`，修复图**原位替换被拒槽位**，其余槽不动；触发命中若被改坏计入 `touched.lost`。修复请求按 `cacheKey(identityOf(system, user, model, maxTokens))` 内容寻址存入答案库；派发前 `quoteOf` 报价 + `refusalOf` 硬拒绝，运行中累计 `spent` 达上限即停发（`stoppedAtBudget`）。新工作流 `.github/workflows/nvbench2-feedback-repair.yml` dispatch-only：冻结 `chat-dev.json.gz` 解压后 SHA-256 钉死 `1735f6ab…`，密钥只出现在唯一 `env:` 行，缓存键含全部改请求的输入哈希、不含 `inputs.`，`budget` 默认 `1.21`，产物 `if: always()` 上传并在 run 页打印读数与门禁。新增 `test/nvbench2-feedback-repair.test.ts`（15 测）与 `test/nvbench2-feedback-repair-workflow.test.ts`（6 测）；`feedback-probe.ts` 的 `loadArtifact` 增加 `rules` 字段校验。

**二、Runner 实测（run `53087919268`，head `2ec38b17`，artifact `nvbench2-feedback-repair-deepseek-chat-k3`）。** 输入 `model=deepseek-chat, k=3, max_tokens=600, budget=1.21, resamples=10000, seed=20270101`，约 3.5 分钟 completed success。

| 量 | 读数 |
| --- | ---: |
| 题数 / 触发（命中 / 未命中） | 750 / 214（106 / 108） |
| 调用 / 修复 / malformed / 失败 / 截断 / 跳过 | 214 / 206 / 8 / 0 / 0 / 0 |
| 触发码合计（题×码） | `E_AGG_ILLEGAL` 158、`W_UNGROUNDED` 126、`E_TYPE_CHANNEL` 45、`E_DUPLICATE_FIELD` 27、`W_FILTER_UNGROUNDED` 9、`W_AGG_UNGROUNDED` 2（和 367） |
| 命中@3 | 52.13% → 51.07% |
| F1@3 | 28.20% → 26.88%（**−1.32pp**） |
| 配对 bootstrap 95% CI（10,000 次，seed 20270101） | **[−1.94, −0.71]pp** |
| 精确 McNemar（discordant 18 / 10） | p = 0.1849 |
| 被触达题（保 / 失 / 救回） | 88 / 18 / 10 |
| 门禁 | `passed=false`（四项全败：+2.0pp 未达、CI 下界 <0、p ≥0.05、malformed 8 ≠0） |
| 成本 | 214 调用、264,424 prompt / 10,980 completion tok、**¥0.2426**（上限 ¥1.21，未触顶；系统提示走前缀缓存 0.04/百万） |

**三、判读。** 触发几乎按命中与未命中 1:1 开火（106 vs 108），在 106 个触发命中中改坏 18 题、108 个触发未命中中只救回 10 题——**一次修复调用在命中与未命中之间无法分辨可改与不可改**，净 −1.32pp 是真实的统计回归（配对 CI 完全在零下）。实际成本 ¥0.2426 远低于派发前报价 ¥0.80464，说明报价与硬上限机制保守但有效。

**四、裁定与登记。** 门禁全败 → **关闭**（不晋升、不派 reasoner-dev 确认臂）：`eval/baseline/closed-levers.json` 新增第 **34** 条 `nvbench2-validator-feedback`（text2viz 9/34）；`eval/prearms/designs.json` 该候选 `ready-for-approval → measured-closed`、`mappedLevers:['nvbench2-validator-feedback']`，其余 5 个携带该文件哈希的候选同步更新；寄存器输出 **7 候选 / 4 域 / 0 就绪 / 0 可派发 → no-dispatch**（此前 awaiting-approval）。同步修复 R514 主仓 CI 红灯：README 指南索引补入 guide 83 与 84（`test/runbooks.test.ts` 要求索引与 `docs/guide/` 一一对应），`2ec38b17` quality gates success。

**五、门禁与测试。** `check-workflows` 53 工作流（24/24 自检）、`check-provider-seams` 12/48、`check-secrets` 1,555 文件 0 命中、`check-commands` 423 命令/132 文档、`check-layering` 11 包/1,122 文件 0 违规、`check-closed-levers` 34/34、`check-changelog` 315 条至 515、`typecheck` 通过；全量 eval **580 文件 / 14,635 通过 | 38 跳过**；eval 覆盖率账本 331 文件：lines 99.73 / statements 99.73 / functions 100 / branches 98.89，`feedback-repair.ts` 与 `feedback-probe.ts` 均四维 100。主仓提交 `cec18d2`→远端 `2ec38b17`、`4aa6e5b`→远端 `c43231ad`。

**六、状态与下一步。** 本轮 **¥0.2426**，累计付费 **¥7.5041**；champion 与全部已发布读数不变（chat dev 31.96 / test 33.02、reasoner dev 34.92 / test 36.54；可实现 oracle 53.83 / 55.14）。产品成熟度 **100% / ready-to-publish**（十一包 1.1.1 已由业主在 npm，本轮不发布 npm）。nvBench 2.0 仍非 SOTA（Step-Text2Vis 81.50、GPT-4o prompting 58.96；差距 chat-dev −49.54pp、reasoner-dev −46.58pp，对 prompting −27.00 / −24.04pp）。剩余约 **1–2 轮 / 0.5–1.5 h / ¥0–10**（不含 D1）；R516 转入巩固收尾（寄存器 0 ready / 0 dispatchable，不再派 paid arm；npm 发布留给业主）。

## 24. R516 结果：研究轮验证型收尾（全门禁复核，0 调用，¥0）

**一、收尾范围。** 寄存器读取 **7 候选 / 4 域 / 0 就绪 / 0 可派发 → `no-dispatch`**，不再派任何 paid arm；34 个封闭杠杆均带证据与理由。在最终树 `4aa6e5b` 上本地复核全部门禁：workflows 53（自检 24/24）、secrets 1,555 文件 0 命中、commands 424 命令/132 文档、layering 11 包/1,122 文件 0 违规、closed-levers 34/34、changelog 316 条（至 516）、doc-inventory 11 包一致、provider-seams 12 文件/48 字面量、npm-publish 11 包/11 规则（不发布）、eval 覆盖率每文件不低于记录目标、prearms 0 就绪 0 可派发。远端 CI 两仓全绿：主仓 `c43231ad` quality gates success、docs 仓 `9a12762e` 全部作业 success；本轮主仓提交 `e650567` → 远端 `7a169a6c`（仅 `CHANGELOG.md` 与 `docs/benchmarks.md` 追加收尾记录）。

**二、口径与下一步。** 本轮 **¥0**，累计付费 **¥7.5041**；无调用、无任何已发布读数变动。产品成熟度 **100% / ready-to-publish**（十一包 1.1.1 已在 npm，由业主发布；本轮不发布 npm）。nvBench 2.0 仍非 SOTA（Step-Text2Vis 81.50、GPT-4o prompting 58.96；我方 champion chat dev 31.96 / test 33.02、reasoner dev 34.92 / test 36.54；可实现 oracle 53.83 / 55.14；差距 −49.54 / −46.58pp，对 prompting −27.00 / −24.04pp）。剩余预算内不再安排研究轮：保持零花费，npm 发布由业主决定；只有在业主批准新的选择信号或新 paid arm 批准位后才恢复推进。


## 25. R517 结果：上下文内 GVS 候选池选择器（chat-first 过门 +2.03pp，¥1.9230）

**一、机制与登记。** R515 关闭后寄存器 0 ready（0 可派发）；自审确认 GVS 的瓶颈在选择而非候选：冻结 chat-dev 上确定性受限候选池的 oracle 命中 506/750（67.47%，F1@3 53.83%），基线 top-3 命中 436/750（58.13%，F1@3 31.96%），默认五特征先验 23.81%，已拟合策略最好仅 +0.62pp。以 Step-Text2Vis（Step-DPO 训练的偏好选择器，81.50 F1@3）为竞品依据，本轮做其**训练免费类比**：一次温度 0 的 chat 调用读表列信息、问题与编号候选图，返回至多 3 个 1-based 索引。实现 `eval/nvbench2/llm-select.ts`（`pnpm bench:nvbench2:llm-select`，19 测，四维 100）：池由 `applyChartConstraints(..., ['count-group-color'])` + 词法接地 `groundingOf` + `enumeratePool`（上限 64）确定性构造，与 `replay-gvs.ts` 一致；池宽 ≤ k 的题（chat-dev 68 题）不调用、保持原样；回复严格解析 `[整数,…]`，越界/非整数/空/不可解析 → malformed；malformed/truncated/failed/skipped 保留基线 top-3 并分别计数；配对 `bootstrapCi`（10,000 次，seed 20270101）+ `mcnemarExact`；门禁 `deltaPp>=2 && ciLowerPp>0 && mcnemarP<0.05 && malformed===0`。登记第 8 个预注册候选 `nvbench2-llm-pool-selector`（`ready-for-approval`，zero-call 上限 70 net wins、measured 成本 basis 2.826358/750 → 投影 ¥2.8264、上限 ¥4.24，决策规则 chat-first + reasoner 确认臂过门方可改 champion）。`.github/workflows/nvbench2-llm-select.yml` dispatch-only：`arm` 选 chat-dev/reasoner-dev、两臂解压 digest 为文件常量（`1735f6ab…` / `e9820c38…`）、密钥仅 env 一行、缓存键不含 `inputs.`、`budget` 默认 4.24、产物 `if: always()` 且 `if-no-files-found: error`。`test/nvbench2-llm-select-workflow.test.ts` 7 测，guide 85 文档化。

**二、Runner 实测（run `53092527786`，head `ac3a9bdd`，deepseek-chat / k=3 / max_tokens=160 / budget=4.24）。**

| 量 | 读数 |
| --- | ---: |
| 题 / eligible / trivial | 750 / 682 / 68 |
| 调用 / 重放 / 失败 / 截断 / malformed / 跳过 | 680 / 2 / 0 / 0 / 0 / 0 |
| 展示候选数 | 18,750 |
| 池 oracle（池内含金图） | 506 / 750 = 67.47% |
| 基线 命中@3 / 召回 / 精确 / F1@3 | 58.13% / 32.51% / 33.56% / **31.96%** |
| 选择后 命中@3 / 召回 / 精确 / F1@3 | 62.00% / 35.16% / 35.04% / **33.99%** |
| ΔF1@3 | **+2.03pp** |
| 配对 bootstrap 95% CI（10,000 次） | [0.88, 3.18]pp |
| 精确 McNemar（discordant 10 / 39） | p = 3.85×10⁻⁵ |
| 触达：changed / kept / lost / recovered | 382 / 171 / 10 / 39 |
| 门禁（+2.0pp、CI 下界 >0、p<0.05、malformed 0） | **四项全过 `passed=true`** |
| 成本（1,066,712 / 4,776 tok） | **¥1.9230**（报价 ¥2.8007，上限 ¥4.24 未触顶；68.7% 报价） |

**三、判读。** 被改动 382 题里救回 39 题、改坏 10 题（净 +29 命中：命中@3 58.13%→62.00%），F1@3 +2.03pp 且配对 CI 完全在零上（p<0.0001）。模型在上下文内能识别候选池里的金图：oracle 的 70 个可救未命中里救回 39 个（显著但非全部）；失手 10 题相对 436 基线命中率仅 2.3%。成本 ¥1.9230 低于报价（预测 68.7%）且远低上限，前缀缓存命中 2 次重放。

**四、确认臂与静默成功 bug 修复。** 按预注册决策规则，chat-first 过门不改变 champion，需 reasoner 确认臂。reasoner-dev 可选题 665，报价 ¥44.5905（`unitPriceOf` 对无规则集的 selector 取该模型最贵实测臂 `replicas.readings.stepsFull`，¥0.0670533/题）；首次派发 run `53093774549`（head `59ad084a`，budget ¥44.59）在报价处被拒（¥0.00 花费、无调用）——却因 `eval/entry.ts` 的 `runIfEntry` 只返回不采用 `main()` 退出码（exit 2 被丢弃）且 upload 为 `if-no-files-found: warn`，工作流显示 success 而无产物。修复：`runIfEntry` 采用同步/异步退出码（经 `applyExit`）；两个 nvbench2 工作流（llm-select 与 feedback-repair）upload 改 `if-no-files-found: error`；`test/eval-entry.test.ts` 增至 6 测并断言两条路径；本地 CLI 验证拒绝退出码 2；提交 `a5c06a2`→远端 `04ec9275`。以 budget ¥44.60 重派 run `53094193839`（head `04ec9275`，arm=reasoner-dev、model=deepseek-reasoner、max_tokens=4096，预计实际 ¥5–9；结果见 R518）。

**五、门禁与状态。** `check-workflows` 54（自检 24/24）、`check-secrets` 1,560 文件 0 命中、`check-commands` 427 命令/133 文档、`check-layering` 11 包/1,125 文件 0 违规、`check-closed-levers` 34/34、`check-changelog` 317 条至 517、`check-doc-inventory` 11 包一致、`check-provider-seams` 12/48、`check-npm-publish` 11 包/11 规则（不发布）、`prearms` 8 候选/4 域/1 就绪/0 可派发 `awaiting-approval`、`typecheck` 通过。本轮 **¥1.9230**，累计付费 **¥9.4271**；champion 未变（chat dev 31.96 / test 33.02、reasoner dev 34.92 / test 36.54；oracle 53.83 / 55.14）。产品成熟度 **100% / ready-to-publish**（十一包 1.1.1 已在 npm，本轮不发布 npm）。nvBench 2.0 仍非 SOTA（Step-Text2Vis 81.50、GPT-4o prompting 58.96；差距 chat-dev −49.54pp / reasoner-dev −46.58pp，对 prompting −27.00 / −24.04pp）。


## 26. R518 结果：pool selector 的 reasoner 确认臂未过 +2.0pp 门槛（+1.78pp）→ 关闭第 35 个杠杆，champion 不变

**一、确认臂实测（run `53103926034`，head `2821e55b`，arm=reasoner-dev，deepseek-reasoner / k=3 / max_tokens=4096 / budget=44.60，冻结 reasoner-dev 解压 digest `e9820c38…`）。**

| 量 | 读数 |
| --- | ---: |
| eligible / trivial | 665 / 85 |
| 调用 / 重放 / 失败 / 截断 / malformed / 跳过 | 240 / 425 / 0 / 0 / 0 / 0 |
| 展示候选数 | 17,016 |
| 池 oracle（池内含金图） | 522 / 750 = 69.60% |
| 基线 命中@3 / 召回 / 精确 / F1@3 | 60.27% / 32.73% / 44.56% / **35.26%** |
| 选择后 命中@3 / 召回 / 精确 / F1@3 | 62.80% / 35.37% / 44.69% / **37.04%** |
| ΔF1@3 | **+1.78pp** |
| 配对 bootstrap 95% CI（10,000 次，seed 20270101） | [0.81, 2.81]pp |
| 精确 McNemar（discordant 9 / 28） | p = 0.00256 |
| 触达：changed / kept / lost / recovered | 299 / 151 / 9 / 28 |
| 门禁（+2.0pp、CI 下界 >0、p<0.05、malformed 0） | **fail：+1.78pp < +2.0pp** |
| 成本（454,816 / 592,902 tok） | **¥5.3857**（报价 ¥44.5905，上限 ¥44.60 未触顶） |

**二、过程与修复。** ① 预注册决策规则要求 chat-first 过门后再在 reasoner 臂确认；首派 reasoner 确认 run `53093774549`（head `59ad084a`，budget 44.59）因报价 ¥44.5905 超上限被拒（¥0 花费）——但因 `eval/entry.ts` 的 `runIfEntry` 丢弃退出码导致工作流伪绿无产物；已修复（`runIfEntry` 经 `applyExit` 采用同步/异步退出码；两工作流 upload 改 `if-no-files-found: error`；`test/eval-entry.test.ts` 6 测；本地 CLI 拒绝退出码 2）：提交 `a5c06a2`→远端 `04ec9275`。② 重派 run `53094193839`（head `04ec9275`，budget 44.60）在 90 分钟 job 上限被取消（已答 425/665 题，`if: always()` 的缓存保存成功）；修复：`timeout-minutes: 90 → 240`、答案缓存键按 run 唯一（`…-<hash>-r${{ github.run_id }}`、restore-keys 前缀兼容旧键，避免 save 冲突或遮蔽新增答案）：提交 `f89719c`→远端 `2821e55b`。③ 续跑 run `53103926034`（head `2821e55b`）：重放 425 答（¥0）+ 新购 240 答，完成得报告（artifact `nvbench2-llm-select-deepseek-reasoner-k3`，18389457556）。

**三、裁定与登记。** 确认臂 ΔF1@3 **+1.78pp < 预注册 +2.0pp 门槛**（尽管 CI 与 McNemar 均在正侧显著、malformed 0）→ 门禁 `passed=false`，按决策规则**不晋升**、champion 不变：`closed-levers.json` 新增第 **35** 条 `nvbench2-llm-select`（text2viz 10/35；证据 `readings/517-nvbench/*`、`readings/518-nvbench/*`，reason 记全读数）；`designs.json` 候选 `ready-for-approval → measured-closed`、`mappedLevers:['nvbench2-llm-select']`，6 个引用 closed-levers 的候选哈希刷新为 `b7c410c0…`；寄存器输出 **8 候选 / 4 域 / 0 就绪 / 0 可派发 → no-dispatch**。测试：`prearms.test.ts`（35 杠杆 byDomain、no-dispatch、日志 0 ready）、`bird-slice-rebucket.test.ts`（35）等，全量 **582 文件 / 14,664 通过 | 38 跳过**。

**四、状态。** 本轮花费：确认 run **¥5.38566864**（报告精确）+ 被取消 run 约 **¥9.54**（425 题、按确认 run 实测单题均值 ¥0.02244 估；该 run 的 usage 不在任何报告中，为估算）→ 本轮约 **¥14.93**，累计约 **¥24.35**（其中 ¥9.54 为估算）。champion 与全部已发布读数不变（chat dev 31.96 / test 33.02、reasoner dev 34.92 / test 36.54；oracle 53.83 / 55.14）。产品成熟度 **100% / ready-to-publish**（十一包 1.1.1 已在 npm，本轮不发布 npm）。nvBench 2.0 仍非 SOTA（Step-Text2Vis 81.50、GPT-4o prompting 58.96；差距 chat-dev −49.54pp / reasoner-dev −46.58pp，对 prompting −27.00 / −24.04pp）。

**五、下一步。** 寄存器 0 就绪 / 0 可派发，selector 杠杆关闭：保持零花费巩固，npm 发布由业主决定；仅在业主批准新的选择信号或新 paid arm 批准位后恢复。

## 27. R519 结果与下一步：宽候选池（七编辑族）+ 热图 colour count 验证器修复，零调用可实现 oracle 53.83→63.86% / 55.14→63.73%；预注册 `wide-pool-refit`

**一、动作。** R517/R518 selector 路线关闭（reasoner 确认 +1.78pp < +2.0pp，第 35 杠杆）后，自审回到候选生成。新增 `eval/nvbench2/core/pool-wide.ts`（`WIDE_POOL_MAX=80`，20 测，四维 100）：旧池在前（cap 64），按序追加 `add-colour`、`aggregate`、`bin`、`timeUnit`、`sort`、`oneOf`、`axis` 七族；只从模型原始 draft 生成、按签名去重、复用既有 source 词表。同步修复 `verifyChart` 对热图 `color:{aggregate:'count'}` 的误拒（dev gold 459/2,321 = 19.8%；修复前 94/105 道命中题候选全被拒），并给 `replay-gvs.ts`/`fit-gvs.ts` 增加 `--pool legacy|wide`（默认 legacy）。

**二、零调用读数（冻结 dev，750 题）。**

| 指标 | chat-dev 旧池 | chat-dev 宽池 | reasoner-dev 旧池 | reasoner-dev 宽池 |
| --- | ---: | ---: | ---: | ---: |
| 池命中率 | 506/750 = 67.47% | **553/750 = 73.73%（+6.27pp）** | 522/750 = 69.60% | **551/750 = 73.47%（+3.87pp）** |
| 可实现 oracle F1@3 | 53.83% | **63.86%（+10.03pp）** | 55.14% | **63.73%（+8.59pp）** |
| 总候选 / 题均 | 18,926 / 25.23 | 30,086 / 40.11 | 17,201 / 22.93 | 25,415 / 33.89 |
| 冻结 R512 preserve 策略 | 31.96→32.49 | 31.96→32.49（0.00pp） | 35.26→35.86 | 35.26→35.86（0.00pp） |

cap 64/80/96/128 命中：chat 550/553/553/553、reasoner 549/551/551/551（cap 80 饱和）。验证器修复使旧池回放 fallback 128/133→6/12、delta +0.57→+0.54pp / +0.70→+0.60pp；champion 不变。宽池没有改变冻结策略的选择（相同图集、拒绝候选 4,598→6,600 / 3,670→4,856）：**上限已抬高，缺的是能定价新候选的选择信号**。

**三、SOTA 差距（产品成熟度 100% / ready-to-publish，十一包 1.1.1 已在 npm，本轮不发布；nvBench 2.0 仍非 SOTA）。**

| 竞品（来源） | 指标 | 竞品 | 我方 | 差距 | 反超路径 |
| --- | --- | ---: | ---: | ---: | --- |
| Step-Text2Vis（榜首） | F1@3 | 81.50% | champion chat dev 31.96% / reasoner dev 34.92% | −49.54 / −46.58pp | 宽池把可实现 oracle 抬到 63.86/63.73；需 `wide-pool-refit` 兑现，或新选择信号/训练分支 |
| GPT-4o prompting（语料基线） | F1@3 | 58.96% | 同上 | −27.00 / −24.04pp | 同上；宽池上限已超过此项 |
| GPT-4o + `-Step` | F1@5 | 60.78% | 32.64 / 36.27%（约束后读数） | −28.14 / −24.51pp | 同上 |

**四、预注册与下一步。** R520 `wide-pool-refit`：`fit-gvs --pool wide`、`embedding: zhipu`、folds 5、resamples 10000、seed 20270101、沿用 15 权重、成本上限 ≤¥0.05；dev 门 reasoner dev ≥+2.0pp / CI 下界 >0 / McNemar p<0.05 / chat OOF ≥0；test 门 chat test ≥+1.0pp；形状门 0 malformed。本轮 **¥0**，累计付费 **¥24.35**；等待智谱 Embedding 配额恢复后派发（剩余约 1–2 轮 / 1–1.5 h / ¥0–0.05，不含 D1）。

## 28. R520 结果与下一步：嵌入 429 流量控制 + `wide-pool-refit` 派发关闭（第 36 杠杆，champion 不变，¥0.0171）

**一、动作。** 用户确认智谱 429 是限流（余额充足），要求流量控制与退避重试。先改 `packages/ai/src/embedding.ts`：请求间隔下限 `minIntervalMs`、`Retry-After`（秒数/HTTP-date，上限 `maxRetryDelayMs`）、跨 batch 共享冷却、429 后自适应加宽间隔（上限 `maxIntervalMs`）、可注入 `now`；`zhipu` 配置 `retries 8 / retryDelayMs 1500 / jitter 0.5 / maxRetryDelayMs 30000 / minIntervalMs 200 / maxIntervalMs 5000`，spec/注册表/config 转发。工作流 `nvbench2-gvs.yml` 增加 `pool` 输入并派发预注册 `wide-pool-refit`（run `53118652660`，head `85d26791`，zhipu，wide，folds 5，resamples 10000，seed 20270101）：70 秒，嵌入 8 calls / 8,497 texts / 34,225 tokens / ¥0.0171（上限 ¥0.05）。

**二、读数。** 24,794 行 / 1,735 正例，Platt 选中（OOF 0.2067），gold prior 3，roster `preserve`；新族权重全负：sourceAxis −1.260、sourceAggregate −0.715、sourceTransform −2.075、sourceReplace −0.386（modelSupport +3.231、sourceSwap +1.859）。

| roster | chat-dev OOF | reasoner dev | 平均 |
| --- | ---: | ---: | ---: |
| full | 31.96 → 27.22（−4.74pp） | 35.26 → 29.96（−5.30pp） | −5.02pp |
| preserve | 31.96 → 32.48（+0.52pp，CI [0.11,0.95]） | 35.26 → 35.96（+0.70pp，CI [0.15,1.27]，p 0.25） | +0.61pp |

探索性 chat test 33.02 → 33.67（+0.65pp，CI [0.19,1.19]，p 0.125）；0 malformed；重复字段 33→9 / 76→14；语义层宽池 oracle 74.00% / 73.47% / 69.51%。**门槛失败（reasoner +0.70pp < +2.0pp；test +0.65pp < +1.0pp）→ `nvbench2-gvs-wide-pool-refit` 关闭为第 36 杠杆（text2viz 11/36），champion 不变。**

**三、SOTA 差距（产品成熟度 100% / ready-to-publish，十一包 1.1.1 已在 npm，本轮不发布；nvBench 2.0 仍非 SOTA）。**

| 竞品（来源） | 指标 | 竞品 | 我方 | 差距 | 反超路径 |
| --- | --- | ---: | ---: | ---: | --- |
| Step-Text2Vis（榜首） | F1@3 | 81.50% | champion chat dev 31.96% / reasoner dev 34.92% | −49.54 / −46.58pp | 宽池可实现 oracle 63.86/63.73；需通道级/列表式选择信号 |
| GPT-4o prompting（语料基线） | F1@3 | 58.96% | 同上 | −27.00 / −24.04pp | 同上；宽池上限已超过此项 |
| GPT-4o + `-Step` | F1@5 | 60.78% | 32.64 / 36.27%（约束后读数） | −28.14 / −24.51pp | 同上 |

**四、下一步。** 候选池宽度已非瓶颈：宽池对 oracle 抬升 +10.03/+8.59pp 但逐点逻辑回归给新族全负权重，LLM 上下文选择器也只到 +2.03/+1.78pp。R521 设计**通道级/列表式选择信号**（把候选通道与问题语义对齐比较）并在预注册登记成本上限。本轮 ¥0.0171，累计约 ¥24.37；剩余约 1–2 轮 / 1–1.5 h（不含 D1）。


## 29. R521 结果与下一步：通道级选择策略过门（champion 重定 35.21 / 34.08 / 38.18，¥0.0171）

**一、动作。** 新增 `eval/nvbench2/core/channel.ts`：27 个纯通道级特征 + 28 权重逻辑策略（shared IRLS、Platt/isotonic 由 OOF log-loss 选），并新增 `modelOrder:'score'`（按校准概率重排模型自身多答图，释放第 4+ 张）；`fit-gvs.ts` 增 `--selector base|channel` 与四 roster（full / preserve / preserve-score / model-rerank），`chooseChannelRoster` 只从通过预注册 dev 门的 roster 中取均值最高者（付费前 §21 修订）；`replay-gvs.ts` 增 `--channel-policy`；`nvbench2-gvs.yml` 增 `selector` 输入；`test/nvbench2-channel.test.ts` 22 测 + 四文件追加，核心四维 100。

**二、Runner 读数（run `53126167745`，head `d8dc89c5`，embedding zhipu、pool wide、selector channel、folds 5、resamples 10000、seed 20270101，81 秒，¥0.0171）。** 24,794 行 / 1,735 正例，isotonic 选中（OOF 0.2185），gold prior 3；权重最大正值为 rectXBeforeY +2.204、maxMentionUsed +1.543、filterCue +1.079、namedShare +0.678、yId +0.553、questionOrderAgrees +0.465；负值 literalMismatch −2.435、fieldCountNorm −2.033、yDate −1.408、bothId −1.274、xCat −1.249、xQuant −1.040、bias −3.362。

| roster | chat-dev OOF | reasoner dev | 平均 |
| --- | ---: | ---: | ---: |
| full | 31.96 → 22.68（−9.28pp，p 2.8e-14） | 35.26 → 22.51（−12.76pp，p 2.5e-17） | −11.02pp |
| preserve | 31.96 → 32.29（+0.33pp，p 2.4e-4） | 35.26 → 35.33（+0.07pp，p 7.6e-6） | +0.20pp |
| preserve-score | 31.96 → **35.21**（+3.25pp，CI [2.33,4.23]，p 3.1e-5，0/16） | 35.26 → **38.18**（+2.92pp，CI [1.80,4.07]，p 4.8e-7，0/22） | **+3.08pp** |
| model-rerank | 31.96 → 35.42（+3.46pp，p 0.25，0/3） | 35.26 → 38.36（+3.10pp，p 0.125，0/4） | +3.28pp（gate 排除） |

探索性 chat test 33.02 → **34.08**（+1.06pp，CI [0.48,1.70]，p 7.6e-6，0/18）；0 malformed，重复字段 33→9 / 76→14；语义层宽池 oracle 74.00% / 73.47% / 69.51%。**全部预注册门槛通过 → `nvbench2-gvs-channel-policy` 成为候选选择器，champion 重定为 chat-dev 35.21% / chat-test 34.08% / reasoner-dev 38.18% F1@3（F1@5 同值；reasoner-test 无带 samples 冻结臂未重读）；无新关闭杠杆（36 个，text2viz 11/36）。**

**三、SOTA 差距（产品成熟度 100% / ready-to-publish，十一包 1.1.1 已在 npm，本轮不发布；nvBench 2.0 仍非 SOTA）。**

| 竞品（来源） | 指标 | 竞品 | 我方（新 champion） | 差距 | 反超路径 |
| --- | --- | ---: | ---: | ---: | --- |
| Step-Text2Vis（榜首） | F1@3 | 81.50% | chat dev 35.21% / reasoner dev 38.18% | −46.29 / −43.32pp | 宽池 oracle 74.00/73.47；先做通道特征/校准与定向候选生成，再评估 D1 外训练分支 |
| GPT-4o prompting（语料基线） | F1@3 | 58.96% | 同上 | −23.75 / −20.78pp | 同上；champion 已超自身约束基线 +3.25/+2.92pp |
| GPT-4o + `-Step` | F1@5 | 60.78% | 35.21 / 38.18%（F1@5 同 F1@3） | −25.57 / −22.60pp | 同上 |

**四、下一步。** 通道选择器把 oracle 兑现 +3.25/+2.92pp，剩余约 39pp 的 oracle 差距需拆为候选缺失与通道排序误差：优先新通道特征/更强校准与高价值编辑族定向候选生成，仍以 Runner 零模型调用 + 嵌入 ≤¥0.05 迭代；reasoner-test 等新冻结臂确认。本轮 **¥0.0171**，累计付费约 **¥24.39**；剩余约 2–4 轮 / 2–4 h（不含 D1）。

## 30. R522 结果与下一步：通道交互基过门（champion 重定 35.82 / 34.27 / 38.71，¥0.0171）

**一、动作。** 零调用分解显示 champions 剩余误差主要是 ranked（chat-dev 13.7%、上限 +4.61pp；reasoner 10.1%、+3.54pp；chat-test +4.93pp）与 missing（26.3%/26.5%）；二阶枚举加宽池 OOF 仅 +0.03/+0.14pp（池宽非杠杆），故在 `eval/nvbench2/core/channel.ts` 加入 `modelAuthored` 指示与 24 个固定二次交互（`CHANNEL_INTERACTIONS`，左乘右，平方项），基 27 → 52 特征、权重 28 → 53；旧 R521 策略缺新键按 0 且字节等价；`channelWeightsOf` 宽度强制 53；`fit-gvs.ts` 行改 `ChannelBasis`；`test/nvbench2-channel.test.ts` 新增 basis 组 + replay/fit 用例，`core/channel.ts` 四维 100；预注册 §22 付费前登记（24 项按 chat-dev 全 406 项二次基 |标准化系数| 取前 24，冻结后未读 test）。

**二、Runner 读数（run `53130213126`，head `0b1f861b`，embedding zhipu、pool wide、selector channel、folds 5、resamples 10000、seed 20270101，75 秒，¥0.0171）。** 24,794 行 / 1,735 正例，Platt 选中（OOF 0.1748 vs isotonic 0.1804），gold prior 3，53 权重；权重最大正值 fieldCountNorm +7.531、binCue_fieldCountNorm +5.518、markCue +5.199、xDate +4.964、rectXBeforeY +4.917、xQuant_yCat +4.112、binCue +3.684、filterCue +3.661、topQuantPlaced +3.156、modelAuthored +2.290；负值 binCueSq −12.876、bias −10.052、rectXBeforeY_xDate −10.019、fieldCountNormSq −7.849、yCat_fieldCountNorm −4.845、filterCueSq −3.927、rectXBeforeYSq −3.670、yDate_binCue −3.188。

| roster | chat-dev OOF | reasoner dev | 平均 |
| --- | ---: | ---: | ---: |
| full | 31.96 → 35.30（+3.34pp，p 0.289，33/24） | 35.26 → 37.59（+2.33pp，p 0.618，20/16） | +2.83pp |
| preserve | 31.96 → 32.82（+0.86pp，p 0.00195，10/0） | 35.26 → 35.59（+0.33pp，p 0.00391，9/0） | +0.59pp |
| preserve-score | 31.96 → **35.82**（+3.86pp，CI [2.86,4.92]，p 0.0963，13/5） | 35.26 → **38.71**（+3.45pp，CI [2.39,4.55]，p 0.0490，13/4） | **+3.66pp** |
| model-rerank | 31.96 → 35.52（+3.56pp，p 0.727，3/5） | 35.26 → 38.64（+3.38pp，p 1.0，4/4） | +3.47pp（gate 排除） |

仅 `preserve-score` 过 dev gate（chat OOF +3.86pp ≥0；reasoner +3.45pp ≥+2.0pp、CI 下界 +2.39pp >0、p 0.0490 <0.05、13>4）；探索性 chat test 33.02 → **34.27**（+1.25pp，CI [0.73,1.84]，p 1.22e-4，0/14，fallback 7）；0 malformed，重复字段 76→14，图表 2,124→2,092；语义层宽池 oracle 74.00% / 73.47% / 69.51% 不变（增益来自选择）。**全部预注册门槛通过 → `nvbench2-gvs-channel-interactions` 冻结为候选选择器，champion 重定为 chat-dev 35.82% / chat-test 34.27% / reasoner-dev 38.71% F1@3（F1@5 同值；reasoner-test 无带 samples 冻结臂未重读）；无新关闭杠杆（36 个，text2viz 11/36）。**

**三、SOTA 差距（产品成熟度 100% / ready-to-publish，十一包 1.1.1 已在 npm，本轮不发布；nvBench 2.0 仍非 SOTA）。**

| 竞品（来源） | 指标 | 竞品 | 我方（新 champion） | 差距 | 反超路径 |
| --- | --- | ---: | ---: | ---: | --- |
| Step-Text2Vis（榜首） | F1@3 | 81.50% | chat dev 35.82% / reasoner dev 38.71% | −45.68 / −42.23pp | 宽池 oracle 74.00/73.47；先做定向候选生成（add:size+agg:y、add:color+add:size、mark bar→line+agg:y 等）与更强校准/交互选择，再评估 D1 外训练分支 |
| GPT-4o prompting（语料基线） | F1@3 | 58.96% | 同上 | −23.14 / −20.69pp | 同上；champion 已超自身约束基线 +3.86/+3.45pp |
| GPT-4o + `-Step` | F1@5 | 60.78% | 35.82 / 38.71%（F1@5 同 F1@3） | −24.96 / −22.51pp | 同上 |

**四、下一步。** 交互基与 `modelAuthored` 把 oracle 兑现 +3.86/+3.45pp；剩余约 35pp oracle 差距聚焦 chat test 106 题 ranked（上限 +4.93pp）与 231 题 missing：优先高价值编辑族定向候选生成与更强校准/交互选择，仍以 Runner 零模型调用 + 嵌入 ≤¥0.05 迭代；reasoner-test 等新冻结臂确认。本轮 **¥0.0171**，累计付费约 **¥24.41**；剩余约 2–4 轮 / 2–4 h（不含 D1）。

## 31. R523 结果与下一步：扩展通道基过门（champion 重定 36.60 / 34.46 / 40.45，¥0.0171）

**一、动作。** R522 后 champions 零调用误差分解：chat-dev OOF hit 446（59.5%）/ ranked 107（14.3%，上限 +4.80pp）/ missing 197（26.3%）；reasoner-dev hit 461（61.5%）/ ranked 90（12.0%，+4.40pp）/ missing 199（26.5%）；chat-test hit 414（55.1%）/ ranked 106（14.1%，+4.93pp）/ missing 231（30.8%）；ranked 中 `axis` 最大（44/107、32/90、45/106）。`eval/nvbench2/core/channel.ts` 把通道基从 52 扩为 165 特征（166 权重）：27 通道 + `modelAuthored` + 9 来源指示 + 128 固定二次交互（R522 24 项同名同序 + 104 项按全 406 项二次基排名追加，冻结后未读 test）；`channelBasisOf(features, modelAuthored, source?)`（source 可选）、`channelWeightsOf` 强制 166 宽度、`channelWeightsFromJson` 新键缺省 0 且旧策略字节等价；`scoreChannelCandidates` 与 `fit-gvs.ts` 传 `candidate.source`；预注册 §23 付费前登记；测试 `test/nvbench2-channel.test.ts` 27 测，`core/channel.ts` 四维 100，全量 584 文件 / 14,737 通过 | 38 跳过。

**二、Runner 读数（run `53135784348`，head `04ff4692`，embedding zhipu、pool wide、selector channel、folds 5、resamples 10000、seed 20270101，178 秒，¥0.0171）。** 24,793 行 / 1,735 正例，Platt 选中（OOF 0.1485 vs isotonic 0.1516），gold prior 3，166 权重；权重最大绝对值：binCueSq −23.39、xBeforeY_rectXBeforeY −18.46、rectXBeforeYSq −15.75、rectXBeforeY_xDate −14.62、bothId_binCue +13.92、yCat_colorCountOnRect +13.25、yQuant_colorCountOnRect +13.22、questionOrderAgrees_bothId −12.45、binCue_fieldCountNorm +11.92、literalMismatch_colorCountOnRect −11.43。

| roster | chat-dev OOF | reasoner dev | 平均 |
| --- | ---: | ---: | ---: |
| full | 31.96 → 38.18（+6.22pp，p 0.820，40/37） | 35.26 → 40.31（+5.05pp，p 0.504，31/25） | +5.64pp |
| preserve | 31.96 → 32.99（+1.03pp，p 0.00391，9/0） | 35.26 → 36.61（+1.35pp，p 4.88e-4，12/0） | +1.19pp |
| preserve-score | 31.96 → **36.60**（+4.64pp，CI [3.60,5.72]，p 0.0225，11/2） | 35.26 → **40.45**（+5.19pp，CI [3.98,6.42]，p 3.05e-5，16/0） | **+4.91pp** |
| model-rerank | 31.96 → 36.16（+4.20pp，p 1.0，3/2） | 35.26 → 39.36（+4.10pp，p 0.125，4/0） | +4.15pp（gate 排除） |

仅 `preserve-score` 过 dev gate（chat OOF +4.64pp ≥0；reasoner +5.19pp ≥+2.0pp、CI 下界 +3.98pp >0、p 3.05e-5 <0.05、16>0）；探索性 chat test 33.02 → **34.46**（+1.45pp，CI [0.84,2.08]，p 1.22e-4，0/14，fallback 7）；0 malformed，重复字段 76→14，图表 2,124→2,117；语义层宽池 oracle 74.00% / 73.47% / 69.51% 不变。**全部预注册门槛通过 → `nvbench2-gvs-channel-expanded-basis` 冻结为候选选择器，champion 重定为 chat-dev 36.60% / chat-test 34.46% / reasoner-dev 40.45% F1@3（F1@5 同值；reasoner-test 无带 samples 冻结臂未重读）；无新关闭杠杆（36 个，text2viz 11/36）。**

**三、SOTA 差距（产品成熟度 100% / ready-to-publish，十一包 1.1.1 已在 npm，本轮不发布；nvBench 2.0 仍非 SOTA）。**

| 竞品（来源） | 指标 | 竞品 | 我方（新 champion） | 差距 | 反超路径 |
| --- | --- | ---: | ---: | ---: | --- |
| Step-Text2Vis（榜首） | F1@3 | 81.50% | chat dev 36.60% / reasoner dev 40.45% | −44.90 / −41.05pp | 宽池 oracle 74.00/73.47；先做定向候选生成（add:size+agg:y、add:color+add:size、mark bar→line+agg:y 等）与更强校准/交互选择，再评估 D1 外训练分支 |
| GPT-4o prompting（语料基线） | F1@3 | 58.96% | 同上 | −22.36 / −18.51pp | 同上；champion 已超自身约束基线 +4.64/+5.19pp |
| GPT-4o + `-Step` | F1@5 | 60.78% | 36.60 / 40.45%（F1@5 同 F1@3） | −24.18 / −20.33pp | 同上 |

**四、下一步。** 扩展通道基把 oracle 兑现 +4.64/+5.19pp；剩余 oracle 差距 chat-dev 37.40pp / reasoner 33.02pp / chat-test 35.05pp 聚焦 chat-test 106 题 ranked（上限 +4.93pp）与 231 题 missing：优先高价值编辑族定向候选生成与更强校准/交互选择，仍以 Runner 零模型调用 + 嵌入 ≤¥0.05 迭代；reasoner-test 等新冻结臂确认。本轮 **¥0.0171**，累计付费约 **¥24.43**；剩余约 2–4 轮 / 2–4 h（不含 D1）。

## 32. R524 结果与下一步：组合候选池过门（champion 重定 38.15 / 36.75 / 40.97，¥0.0171）

**一、动作。** R523 后缺题带 chat-dev 197/750（26.3%）、reasoner-dev 199/750（26.5%）；2,321 个 dev gold 全落入五类模板（0 违例）且几乎都是多面联合编辑。新增 `eval/nvbench2/core/template.ts`（`arc`/`rect`/`boxplot`/`point`/`xy` 模板谓词）与 `eval/nvbench2/core/pool-composed.ts`（`COMPOSED_POOL_MAX=120`，宽池模板过滤优先、六族 `add-colour/aggregate/add-size/mark/drop-colour/reshape` 第二轮编辑、跨族轮转、签名去重、`isTemplateChart` 门控、model 保留）；`CANDIDATE_SOURCES` 加 `shape`（11 项），`CHANNEL_SOURCE_INDICATORS` 加 `sourceShape`（10 项），基 166 特征 / 167 权重，旧策略缺键按 0 字节等价；`fit-gvs.ts`/`replay-gvs.ts` 加 `--pool composed`，工作流 `pool` 选项加 `composed`；预注册 §24 付费前登记（dev gate 同 R507；promotion reasoner-dev > 40.45% 且 chat-dev ≥ 36.30%；test chat-test ≥ 33.96%、0 malformed、重复字段不增；成本 ≤¥0.05）。测试新增模板 7 测 + 组合池 12 测，nvbench2 47 文件 / 923 通过；eval 套件 586 文件 / 14,758 通过 | 38 跳过；两个新模块四维 100/100/100/100。

**二、Runner 读数（run `53143305251`，head `147bf891`，embedding zhipu、pool composed、selector channel、folds 5、resamples 10000、seed 20270101，288 秒，¥0.0171）。** 55,227 行 / 2,097 正例，Platt 选中（OOF 0.0935 vs isotonic 0.0971），gold prior 3，167 权重（sourceShape −1.58、modelAuthored +1.19；binCueSq −19.38、xBeforeY_rectXBeforeY −13.02、yCat_colorCountOnRect +12.20、yQuant_colorCountOnRect +11.96、rectXBeforeYSq −11.51、bothId_binCue +10.98）。

| roster | chat-dev OOF | reasoner dev | 平均 |
| --- | ---: | ---: | ---: |
| **full** | 31.96 → **38.15**（+6.19pp，CI [4.40,7.99]，p 0.00731，34/61） | 35.26 → **40.97**（+5.71pp，CI [4.00,7.46]，p 2.24e-5，19/56） | **+5.95pp** |
| preserve | 31.96 → 33.25（+1.29pp，p 1.53e-5，0/17） | 35.26 → 37.35（+2.09pp，p 9.31e-10，0/31） | +1.69pp |
| preserve-score | 31.96 → 36.83（+4.87pp，CI [3.81,5.98]，p 2.10e-5，1/20） | 35.26 → 41.14（+5.88pp，CI [4.65,7.14]，p 1.16e-10，0/34） | +5.37pp |
| model-rerank | 31.96 → 36.12（+4.16pp，p 0.625，1/3） | 35.26 → 39.36（+4.10pp，p 0.125，0/4） | +4.13pp（gate 排除） |

`full` 全过 dev gate（chat OOF +6.19pp ≥0；reasoner +5.71pp ≥+2.0pp、CI 下界 +4.00pp >0、p 2.24e-5 <0.05、56>19）且均值最高 → 冻结 `full`。探索性 chat test 33.02 → **36.75**（+3.73pp，CI [1.99,5.46]，p 2.02e-6，30/80，fallback 2）；0 malformed，重复字段 76→3，图表 2,124→1,680；组合池语义 oracle 82.27% / 82.67% / 79.23%（617/750、620/750、595/751；R523 宽池 74.00 / 73.47 / 69.51）。**全部预注册门槛通过 → champion 重定为 chat-dev 38.15% / chat-test 36.75% / reasoner-dev 40.97% F1@3（F1@5 同值；reasoner-test 无带 samples 冻结臂未重读）；无新关闭杠杆（36 个，text2viz 11/36）。**

**三、SOTA 差距（产品成熟度 100% / ready-to-publish，十一包 1.1.1 已在 npm，本轮不发布；nvBench 2.0 仍非 SOTA）。**

| 竞品（来源） | 指标 | 竞品 | 我方（新 champion） | 差距 | 反超路径 |
| --- | --- | ---: | ---: | ---: | --- |
| Step-Text2Vis（榜首） | F1@3 | 81.50% | chat dev 38.15% / reasoner dev 40.97% | −43.35 / −40.53pp | 组合池 oracle 82.27/82.67，池覆盖已接近榜首；下一步把 ~41–44pp oracle 差距转成选择增益（模板类型指示/模板×来源交互、逐模板校准、验证器拒绝候选特征），再评估 D1 外训练分支 |
| GPT-4o prompting（语料基线） | F1@3 | 58.96% | 同上 | −20.81 / −17.99pp | 同上；champion 已超自身约束基线 +6.19/+5.71pp |
| GPT-4o + `-Step` | F1@5 | 60.78% | 38.15 / 40.97%（F1@5 同 F1@3） | −22.63 / −19.81pp | 同上 |

**四、下一步。** 组合池把 oracle 抬高约 8–10pp 而选择器兑现 +6.19/+5.71pp，剩余 ~41–44pp oracle 差距主要是池内排序误差：下一臂优先更强的模板/来源交互选择与逐模板校准，并把 `full` 的验证器拒绝候选复核纳入特征；仍以 Runner 零模型调用 + 嵌入 ≤¥0.05 迭代；reasoner-test 等新冻结臂确认。本轮 **¥0.0171**，累计付费约 **¥24.44**；剩余约 1–3 轮 / 1–3 h（不含 D1）。

## 33. R525 结果与下一步：变体感知选择下限过门（champion 重定 40.24 / 38.58 / 43.98，¥0.0171）

**一、动作。** R524 后零调用误差分解显示缺题集中在 ranked 带（chat-dev 119 / reasoner-dev 117，完美排序上限 66.37/66.08），根因是 95.1% 的 gold 为近变体而 R504 停止规则用 `(1−overlap)` 把近变体折到近零。新增可选 `SelectionOptions.probabilityFloor` 与 `ChannelPolicy.probabilityFloor`（非负有限数，缺省逐字节运行 R504 规则，旧策略载入不变）；`fit-gvs.ts` 加 `CHANNEL_PROBABILITY_FLOORS = [0, 0.005, 0.01, 0.02, 0.03, 0.05, 0.08, 0.12]` 与 `chooseProbabilityFloor`（chat-dev OOF `full` 逐点 replay，取最高 F1@3，精确 tie 取大 floor），chosen floor 冻结入策略 JSON、四 roster 价格、日志、报告 `floor: { floor, prices }` 与工作流摘要；`replay-gvs.ts` 上报 `channelPolicy.probabilityFloor`；预注册 §25 付费前登记（dev gate 同 R507；promotion reasoner-dev > 40.97% 且 chat-dev ≥ 37.85%；test ≥ 36.25%、0 malformed、重复字段不增；成本 ≤¥0.05）。测试 policy +3、channel +1、replay-gvs +1、fit-gvs 扩展，nvbench2 47 文件 / 931 通过；eval 套件 586 文件 / 14,766 通过 | 38 跳过；四改动文件四维 100/100/100/100。

**二、Runner 读数（run `53153009548`，head `a5c4509c`，embedding zhipu、pool composed、selector channel、folds 5、resamples 10000、seed 20270101，308 秒，¥0.0171）。** 55,227 行 / 2,097 正例，Platt 选中（OOF 0.0935 vs isotonic 0.0970），gold prior 3，167 权重，`probabilityFloor: 0.03`（chat-dev OOF 网格 40.03/40.13/40.11/40.18/**40.24**/40.06/40.07/39.97%）。

| roster | chat-dev OOF | reasoner dev | 平均 |
| --- | ---: | ---: | ---: |
| **full** | 31.96 → **40.24**（+8.28pp，CI [6.41,10.11]，p 8.4e-8，18/67） | 35.26 → **43.98**（+8.72pp，CI [6.78,10.61]，p 1.8e-12，10/71） | **+8.50pp** |
| preserve | 31.96 → 33.10（+1.14pp，p 3.8e-6，0/19） | 35.26 → 38.67（+3.41pp，p 4.5e-13，0/42） | +2.27pp |
| preserve-score | 31.96 → 36.71（+4.75pp，CI [3.61,5.92]，p 5.7e-6，1/22） | 35.26 → 42.53（+7.27pp，CI [5.81,8.73]，p 2.8e-14，0/46） | +6.01pp |
| model-rerank | 31.96 → 36.12（+4.16pp，p 0.625，1/3） | 35.26 → 39.36（+4.10pp，p 0.125，0/4） | +4.13pp（gate 排除） |

`full` 全过 dev gate（chat OOF +8.28pp ≥0；reasoner +8.72pp ≥+2.0pp、CI 下界 +6.78pp >0、p 1.8e-12 <0.05、71>10）且均值最高 → 冻结 `full`。探索性 chat test 33.02 → **38.58**（+5.56pp，CI [3.88,7.26]，p 3.8e-11，21/89，fallback 12）；0 malformed，重复字段 76→7，图表 2,124→2,201；组合池语义 oracle 82.27% / 82.67% / 79.23%（617/750、620/750、595/751）。**全部预注册门槛通过 → champion 重定为 chat-dev 40.24% / chat-test 38.58% / reasoner-dev 43.98% F1@3（较 R524 同池同基同语义层 +2.09 / +1.83 / +3.01pp；F1@5 同值；reasoner-test 无带 samples 冻结臂未重读）；无新关闭杠杆（36 个，text2viz 11/36）。**

**三、SOTA 差距（产品成熟度 100% / ready-to-publish，十一包 1.1.1 已在 npm，本轮不发布；nvBench 2.0 仍非 SOTA）。**

| 竞品（来源） | 指标 | 竞品 | 我方（新 champion） | 差距 | 反超路径 |
| --- | --- | ---: | ---: | ---: | --- |
| Step-Text2Vis（榜首） | F1@3 | 81.50% | chat dev 40.24% / test 38.58% / reasoner dev 43.98% | −41.26 / −42.92 / −37.52pp | 组合池 oracle 82.27/79.23/82.67，池覆盖已接近榜首；下一步把 ~39–42pp oracle 差距转成选择增益（模板类型指示与模板×来源交互、逐模板校准、验证器拒绝候选特征、floor 与 roster 联合拟合），再评估 D1 外训练分支 |
| GPT-4o prompting（语料基线） | F1@3 | 58.96% | 同上 | −18.72 / −20.38 / −14.98pp | 同上；champion 已超自身基线 +8.28/+8.72pp |
| GPT-4o + `-Step` | F1@5 | 60.78% | 40.24 / 38.58 / 43.98%（F1@5 同 F1@3） | −20.54 / −22.20 / −16.80pp | 同上 |

**四、下一步。** 变体感知下限兑现 +2.09 / +3.01pp，但剩余 ~39–42pp oracle 差距仍主要是池内排序误差：下一臂优先模板类型指示与模板×来源交互、逐模板校准、把验证器拒绝候选复核纳入特征，并考虑 floor 与 roster 联合拟合；仍以 Runner 零模型调用 + 嵌入 ≤¥0.05 迭代；reasoner-test 等新冻结臂确认。本轮 **¥0.0171**，累计付费约 **¥24.46**；剩余约 1–3 轮 / 1–3 h（不含 D1）。

## 34. R526 结果与下一步：overlap-exponent 过门（champion 重定 42.05 / 39.87 / 45.61，¥0.0513）

**一、三臂结果。** 同提交 `e3964882`（远端 `8813e659`）派发三个单机制臂（每臂嵌入退避 10 次尝试 / 2000ms 指数退避 / jitter 0.5 / 最大等待 60s / 最小间隔 600ms / 429 后放宽至 15s；Runner 零模型调用、每臂 ¥0.0171 ≤ ¥0.05）：

| 臂 | run（时长） | 拟合选择 | chat-dev OOF | reasoner-dev | 探索性 chat test | 结论 |
| --- | --- | --- | ---: | ---: | ---: | --- |
| template-calibration | `53157139968`（309s） | Platt，floor 0.02，五模板校准器（arc/boxplot/point/rect/xy） | 40.27（+8.31pp，CI [6.45,10.15]，p 2.2e-8，17/68） | 43.93（+8.67pp，CI [6.79,10.56]，p 2.4e-13，11/77） | 38.60（+5.58pp，22/92，fallback 8） | promotion 差 0.05pp → 关闭 |
| **overlap-exponent** | `53157157865`（407s） | Platt，**exponent 0、floor 0.03** | **42.05**（+10.09pp，CI [8.19,12.00]，p 1.04e-7，21/72） | **45.61**（+10.35pp，CI [8.46,12.24]，p 7.24e-10，16/73） | **39.87**（+6.85pp，CI [5.09,8.58]，p 3.99e-10，22/86，fallback 12） | **全过 → champion** |
| origin-rank | `53157175307`（336s） | Platt，floor 0.02，`originRankNorm` 权重 +0.97524 | 40.40（+8.44pp，CI [6.59,10.28]，p 1.1e-9，14/68） | 43.96（+8.70pp，CI [6.82,10.61]，p 1.5e-16，5/73） | 38.90（+5.89pp，15/89，fallback 4） | promotion 差 0.02pp → 关闭 |

`overlap-exponent` 全过预注册 §26：reasoner-dev 45.61% > 43.98%、chat-dev OOF 42.05% ≥ 39.94%、test 39.87% ≥ 38.08%、0 malformed、重复字段 76 → 7、图表 2,201；floor 网格（exponent 0）41.84/41.94/41.93/41.99/**42.05**/41.75/41.53/41.22%；测试来源 model 1,049 / swap 300 / aggregate 194 / axis 171 / add-channel 148 / replace 147 / shape 65 / mirror 62 / coerce 27 / filter 5。champion 重定为 **chat-dev 42.05% / chat-test 39.87% / reasoner-dev 45.61% F1@3**（较 R525 +1.81 / +1.29 / +1.63pp；F1@5 同值；reasoner-test 待新带 samples 冻结臂）。两未过门臂关闭为 text2viz lever（closed 36 → 38，text2viz 13/38）。本轮 **¥0.0513**，累计付费 **¥24.51**。

**二、SOTA 差距（产品成熟度 100% / ready-to-publish，十一包 1.1.1 已在 npm，本轮不发布；nvBench 2.0 仍非 SOTA）。**

| 竞品（来源） | 指标 | 竞品 | 我方（新 champion） | 差距（chat-dev / chat-test / reasoner-dev） | 反超路径 |
| --- | --- | ---: | ---: | ---: | --- |
| Step-Text2Vis（榜首） | F1@3 | 81.50% | 42.05% / 39.87% / 45.61% | −39.45 / −41.63 / −35.89pp | 组合池 oracle 82.27 / 79.23 / 82.67，池覆盖已接近榜首；剩余 37–40pp 全是排序：在 exponent-0 基上做模板×来源交互、分来源校准、验证器拒绝复核、二阶打分 |
| GPT-4o prompting | F1@3 | 58.96% | 同上 | −16.91 / −19.09 / −13.35pp | 同上；oracle 82.27 已高于该竞品，差距来自排序兑现率 |
| GPT-4o + `-Step` | F1@5 | 60.78% | 同上 | −18.73 / −20.91 / −15.17pp | 同上；F1@5 与 F1@3 同值 |

**三、下一步。** exponent 0 表明 R504 的 `(1−overlap)` 折扣在 R525 下限之上不再有帮助，排序完全依赖校准概率。下一轮仍以三个并行臂推进：① `template-calibration × exponent 0`（独立时 43.93% 距门槛仅 0.05pp，叠加新基应过门）；② 按来源分别校准 / 分来源下限；③ 验证器拒绝候选复核特征 / 二阶打分。每臂嵌入退避 + ≤¥0.05，Runner 零模型调用；剩余约 **1–3 轮 / 1–3 h / 每臂嵌入 ≤¥0.05（不含 D1）**；npm 不发布。

## 35. R527 结果与下一步：source-calibration-zero 过门槛成为 champion（42.07 / 40.09 / 46.38，¥0.0513）

**一、三臂结果。** 同提交 `8136ea8d`（远端 `2595112f`）在 `overlapExponent: 0` champion 基上派发三个单机制臂（每臂嵌入退避与限速同 R526，Runner 零模型调用，每臂 ¥0.0171 ≤ ¥0.05）：

| 臂 | run（时长） | 拟合选择 | chat-dev OOF | reasoner-dev | 探索性 chat test | 结论 |
| --- | --- | --- | ---: | ---: | ---: | --- |
| template-calibration-zero | `53163303904`（378s） | Platt，exponent 0、floor 0.02，五模板校准器 | 42.12（+10.16pp，CI [8.22,12.09]，p 1.6e-7，21/71） | 45.77（+10.51pp，CI [8.63,12.40]，p 5.8e-11，16/78） | 39.95（+6.93pp，22/87，fallback 8） | 全过，reasoner-dev 次高 |
| **source-calibration-zero** | `53163306425`（380s） | Platt，exponent 0、floor 0.02，十来源校准器 | **42.07**（+10.11pp，CI [8.33,11.88]，p 3.5e-10，12/66） | **46.38**（+11.12pp，CI [9.27,12.95]，p 2.1e-13，7/67） | **40.09**（+7.08pp，CI [5.42,8.72]，p 5.4e-12，13/76，fallback 5） | **全过且最高 → champion** |
| warn-features-zero | `53163309934`（292s） | Platt，exponent 0、floor 0.03，权重 −0.451 / −1.299 / +0.369 | 42.31（+10.35pp，CI [8.45,12.25]，p 4.6e-8，20/72） | 45.59（+10.33pp，CI [8.42,12.24]，p 7.2e-10，16/73） | 39.86（+6.84pp，22/84，fallback 10） | promotion 差 0.02pp → 关闭 |

`source-calibration-zero` 全过 §27：reasoner-dev 46.38% > 45.61%、chat-dev OOF 42.07% ≥ 41.75%、test 40.09% ≥ 39.37%、0 malformed、重复字段 76 → 3、图表 2,211；floor 网格 41.87 / 41.92 / 41.97 / **42.07** / 41.94 / 41.74 / 41.65 / 41.61%；测试来源 model 1,161 / swap 330 / aggregate 178 / axis 144 / add-channel 138 / replace 103 / mirror 70 / shape 46 / coerce 29。champion 重定为 **chat-dev 42.07% / chat-test 40.09% / reasoner-dev 46.38% F1@3**（较 R526 +0.02 / +0.23 / +0.77pp；F1@5 同值；reasoner-test 待新带 samples 冻结臂）。`warn-features-zero` 关闭为 text2viz lever（closed 38 → 39，text2viz 14/39）。本轮 **¥0.0513**，累计付费 **¥24.56**。

**二、SOTA 差距（产品成熟度 100% / ready-to-publish，十一包 1.1.1 已在 npm，本轮不发布；nvBench 2.0 仍非 SOTA）。**

| 竞品（来源） | 指标 | 竞品 | 我方（新 champion） | 差距（chat-dev / chat-test / reasoner-dev） | 反超路径 |
| --- | --- | ---: | ---: | ---: | --- |
| Step-Text2Vis（榜首） | F1@3 | 81.50% | 42.07% / 40.09% / 46.38% | −39.43 / −41.41 / −35.12pp | 组合池语义 oracle 82.27 / 79.23 / 82.67，池覆盖已接近榜首；剩余 36–40pp 全是排序：来源×模板联合校准、按来源下限、验证器拒绝复核与二阶交互 |
| GPT-4o prompting | F1@3 | 58.96% | 同上 | −16.89 / −18.87 / −12.58pp | 同上；oracle 已高于该竞品，差距来自排序兑现率 |
| GPT-4o + `-Step` | F1@5 | 60.78% | 同上 | −18.71 / −20.69 / −14.40pp | 同上；F1@5 与 F1@3 同值 |

**三、下一步。** 逐来源校准首次给每个编辑族拟合各自的 Platt 映射并取得最高 reasoner-dev，说明不同来源的分数—命中关系是真实排序信号。下一轮在 source-calibration-zero 基上并行三臂：① 来源×模板联合校准（`(source, template)` 分组，≥阈值且两类齐全才拟合）；② 按来源概率下限（`sourceFloors`）或来源级选择规则；③ 验证器拒绝复核特征与 `warnAggUngrounded` 二阶交互（上轮权重 −1.299 最强）。每臂嵌入退避 + ≤¥0.05，Runner 零模型调用；剩余约 **1–3 轮 / 1–3 h / 每臂嵌入 ≤¥0.05（不含 D1）**；npm 不发布。

## 36. R528 读回：source-best-calibration-zero 成为 champion（42.34 / 40.61 / 46.71，¥0.0684）

R527 读回把 champion 重定为 source-calibration-zero（chat-dev 42.07% / chat-test 40.09% / reasoner-dev 46.38% F1@3，¥0.0513，累计 ¥24.56）。R528 从该基（exponent 0、十来源 Platt、floor 网格）在同一提交 `635e1ec3`（远端 `11f07a80`）并行派发三个单机制 Runner 臂：

| 臂 | 机制 | 门槛 |
| --- | --- | --- |
| `source-template-calibration-zero` | (source, template) 联合 Platt，≥100 行且两类，回退来源→全局 | reasoner-dev > 46.38%；chat-dev OOF ≥ 41.77%；chat test ≥ 39.59%；0 malformed；dup ≤ 7；嵌入 ≤ ¥0.05 |
| `source-best-calibration-zero` | 每来源 Platt vs isotonic 取 OOF log-loss 低者（平局 Platt） | 同上 |
| `warn-interaction-zero` | 三个 `warn*Model` 交互（173 特征/174 权重） | 同上 |

多臂通过取 reasoner-dev F1@3 最高（tie：chat-dev OOF，再 chat test）；失败臂关闭为 text2viz lever。run `53218471305` / `53218477839` / `53218484577`，等待读回；仍非 SOTA（Step-Text2Vis 81.50 / GPT-4o prompting 58.96 / GPT-4o `-Step` F1@5 60.78），组合池语义 oracle 82.27 / 79.23 / 82.67。剩余约 **1–3 轮 / 1–3 h / 每臂嵌入 ≤¥0.05（不含 D1）**。

**读回。** 有效臂 run `53218471305`（`source-template-calibration-zero`，329s）：Platt，十来源 + 32 联合单元，floor 0.03，chat-dev 42.77 / reasoner-dev 45.94 / test 40.23，dup 76→8 → promotion 失败（45.94 ≤ 46.38）且 dup 超 7，关闭。run `53218477839`（`source-best-calibration-zero`，382s）：floor 0.02，`swap` 取 isotonic、其余九来源 Platt，chat-dev **42.34**（+10.38pp，CI [8.59,12.15]，p 3.8e-10，13/68）/ reasoner-dev **46.71**（+11.44pp，CI [9.58,13.26]，p 5.5e-12，10/69）/ test **40.61**（+7.59pp，CI [5.96,9.22]，p 3.6e-13，13/81），0 malformed，dup 76→3，图表 2,213，fallback 5/10/5 → **全过且 reasoner-dev 最高 → champion**。run `53219505042`（`warn-interaction-zero` 修正后，252s；首派 `53218484577` 漏掉按来源基座作废）：floor 0.02，warnAggUngroundedModel −5.54，chat-dev 42.17 / reasoner-dev 46.23 / test 40.35，dup 76→3 → promotion 差 0.15pp 关闭。closed 39→41（text2viz 16/41）；本轮 ¥0.0684（含作废派发），累计 ¥24.63；champion 达 **chat-dev 42.34% / chat-test 40.61% / reasoner-dev 46.71% F1@3**，组合池语义 oracle 82.27 / 79.23 / 82.67（oracle 差距 39.93 / 38.62 / 35.96pp）。**仍非 SOTA**：Step-Text2Vis 81.50（−39.16 / −40.89 / −34.79pp）、GPT-4o prompting 58.96（−16.62 / −18.35 / −12.25pp）、GPT-4o + `-Step` F1@5 60.78（−18.44 / −20.17 / −14.07pp）。**下一步**：在 source-best 基上三臂——按来源分层概率下限、按来源 isotonic/Platt 融合、按来源/模板门控的警告二阶交互（`warnAggUngroundedModel` −5.54 是当前最强权重）；剩余约 **1–3 轮 / 1–3 h / 每臂嵌入 ≤¥0.05（不含 D1）**。

**CI**：读回提交 CI `53221128610` 因 `onTaskUpdate` 超时失败（channel 50s / fit-gvs 63s）；提交 `31577833`（`297a36b7`）抽出 `channelArmSetup` 接线表并优化测试负载后，最终 CI run **`53222287651`** 全绿（channel 31s、fit-gvs 34s，四维覆盖 100）。

## 37. R529 预注册：排序兑现三臂（beta 校准 / 分层收缩 / 排名带校准）

R528 champion 为 chat-dev 42.34% / chat-test 40.61% / reasoner-dev 46.71% F1@3（组合池语义 oracle 82.27 / 79.23 / 82.67，oracle 差距 39.93 / 38.62 / 35.96pp）。R529 在同一提交 `23ca46d3`（远端 `b70ac703`）并行三臂，均以「校准概率必须兑现为选择结果」为目标：`source-beta-calibration-zero`（按来源 Platt / isotonic / beta 三选一，beta 为 Kull 等 AISTATS 2017 三参数 log-complement 校准，非单调回退 Platt）；`source-shrink-calibration-zero`（按来源 Platt 向全局 Platt 分层收缩，`SOURCE_SHRINK_LAMBDAS=[0,50,200,800]` 按 OOF log-loss 选 λ，平局取大 λ）；`rank-band-calibration-zero`（Sato RecSys 2024 顶部排名带校准，`top1/top2/top3/rest` 四带 Platt，≥200 行且两类，优先于联合/模板/来源映射）。文献扫描（Sato 2024、Kull 2017、Manokhin & Grønhaug 2026、PPBC、Clustered Calibration 2025、Hierarchical Graph Calibration 2026、Zhuang 等 2026《Beyond Ranking》、CalArena 2026、OPS ICML 2023）记录于主仓 `docs/guide/95-calibration-to-selection.md`。门槛：reasoner-dev > 46.71% 且 chat-dev OOF ≥ 42.04%；chat test ≥ 40.11%、0 malformed、重复字段 ≤3；每臂嵌入 ≤¥0.05、零模型调用；失败臂关闭为 text2viz lever，多臂通过取 reasoner-dev 最高。四文件四维覆盖 100，等待 Runner 读回。

## 38. R529 读回：source-beta-calibration-zero 成为 champion（42.48 / 40.49 / 46.80，¥0.0513）

R528 champion（chat-dev 42.34% / chat-test 40.61% / reasoner-dev 46.71%，oracle 差距 39.93 / 38.62 / 35.96pp）之上，R529 从同一提交 `23ca46d3`（远端 `b70ac703`）并行派发三个「排序兑现」臂，run `53225707991` / `53225725731` / `53225735573` 均 success，每臂 ¥0.0171（18 calls / 19,107 texts / 34,225 tokens，零模型调用），本轮 **¥0.0513**、累计 **¥24.6836**。

| 臂 | 机制（读数） | chat-dev / reasoner-dev / chat test | 判定 |
| --- | --- | --- | --- |
| `source-beta-calibration-zero` | 按来源 Platt/isotonic/beta 三选一；beta 7（model、add-channel、replace、aggregate、filter、coerce、axis）、isotonic 1（swap）、Platt 2（transform、shape）；floor 0.02（网格 42.29/42.34/42.40/**42.48**/42.36/42.25/42.14/42.01%） | **42.48**（+10.52pp，CI [8.74,12.29]，p 2.05e-10，12/67）/ **46.80**（+11.54pp，CI [9.70,13.37]，p 3.16e-12，10/70）/ **40.49**（+7.47pp，CI [5.82,9.11]，p 2.38e-12，15/82）；0 malformed，dup 76→3，图表 2,213，fallback 5 | 全过 → **champion** |
| `source-shrink-calibration-zero` | λ 网格选 `0`（无收缩），十来源 Platt；floor 0.02 | 42.07 / 46.35 / 40.09；dup 3，图表 2,211，fallback 5 | promotion 失败（46.35 ≤ 46.71）→ 关闭 |
| `rank-band-calibration-zero` | 四带 `top1/top2/top3/rest` Platt 全拟合；`swap` isotonic 其余九来源 Platt；floor 0.03（0.02 与 0.03 平局取大） | 41.98 / 45.52 / 39.97；dup 3，图表 2,211，fallback 4 | promotion（45.52 ≤ 46.71）与 test（39.97 < 40.11）双失败 → 关闭 |

champion 重定为 **chat-dev 42.48% / chat-test 40.49% / reasoner-dev 46.80% F1@3**（+0.14 / −0.12 / +0.09pp）；closed 41→**43**（text2viz 18/43）；组合池语义 oracle 82.27 / 79.23 / 82.67（oracle 差距 39.79 / 38.74 / 35.87pp）。**仍非 SOTA**：Step-Text2Vis 81.50（−39.02 / −41.01 / −34.70pp）、GPT-4o prompting 58.96（−16.48 / −18.47 / −12.16pp）、GPT-4o `-Step` F1@5 60.78（−18.30 / −20.29 / −13.98pp）。读回审计另修复 `sourceShrinkLambda` 未入冻结策略/replay 的溯源缺口（四文件覆盖仍 100）。**下一步反超路径**（beta champion 基上并行三臂）：① 期望 F1 自适应截断（Zhuang 等 2026，替代固定 floor 网格）；② 按来源门控的校验器复核交互（`warnAggUngroundedModel` −5.54 最强权重）；③ Venn-Abers / spline 校准器加入按来源选择（CalArena）。预注册 head `71166130` CI run `53232545824` 全绿；读回提交 `362ad047`（远端 `adf5bee3`）CI run `53234336046` **全绿**（quality gates、非模型 prompt/展示检查、benchmark/ablation 均 success；BIRD 与 live NL skipped；Pages `53234336056` success）。剩余约 **1–3 轮 / 1–3 h / 每臂嵌入 ≤¥0.05（不含 D1）**；产品成熟度 100% / ready-to-publish（npm 不发布）。

## 39. R530 预注册：beta champion 基上的决策规则 / 校准集成 / 告警否决三臂

R529 champion 为 chat-dev 42.48% / chat-test 40.49% / reasoner-dev 46.80% F1@3（组合池语义 oracle 82.27 / 79.23 / 82.67，oracle 差距 39.79 / 38.74 / 35.87pp）。R530 在同一提交并行三臂，继续「排序兑现」主题：`expected-f1-cutoff-zero`（每问题期望 F1 插件截断替代固定 floor：`p·(k+S_total) > S` 才纳入下一候选，`expectedF1Cutoff: true`，不查 floor 网格）；`source-ensemble-calibration-zero`（按来源 OOF log-loss 距最优 ≤0.005 nats 的 Platt/isotonic/beta 组成 `{ kind: 'ensemble', members }`，概率取均值）；`veto-agg-ungrounded-zero`（`vetoWarnings: ['W_AGG_UNGROUNDED']` 选择前硬否决，把 R528 最强交互权重 −5.54 转为门控）。文献扫描（Zhuang 等 2026 期望 F1 截断、Lipton 等 2014 F1 最优阈值、Thies 等 ICML 2026 top-k 校准层级、Manokhin PMLR v329 2026「校准可能伤害强模型」、Kull 等 beta、Geifman & El-Yaniv 选择性分类）记于主仓 `docs/guide/96-decision-rule-and-ensemble.md`。门槛：reasoner-dev > 46.80% 且 chat-dev OOF ≥ 42.18%；chat test ≥ 39.99%、0 malformed、重复字段 ≤3；每臂嵌入 ≤¥0.05、零模型调用；失败臂关闭为 text2viz lever，多臂通过取 reasoner-dev 最高。四文件四维覆盖 100，等待 Runner 读回。


## 40. R530 读回：veto-agg-ungrounded-zero 成为 champion（42.67 / 40.54 / 46.90，¥0.0513）

R529 champion（chat-dev 42.48% / chat-test 40.49% / reasoner-dev 46.80%，oracle 差距 39.79 / 38.74 / 35.87pp）之上，R530 从同一提交 `c0e67f0b`（远端 `71166130`）并行派发三个决策层/校准层/校验门臂，run `53232651239`（veto，376s）/ `53232588966`（ensemble，387s）/ `53232578228`（expected-f1，362s）均 success，veto 与 ensemble 各 ¥0.0171（18 calls / 19,107 texts / 34,225 tokens），expected-f1 ¥0.0171（10 calls / 10,619 texts，跳过 floor 网格重放），本轮 **¥0.0513**、累计 **¥24.7349**，零模型调用；预注册 head CI run `53232545824` 全绿。

| 臂 | 机制（读数） | chat-dev / reasoner-dev / chat test | 判定 |
| --- | --- | --- | --- |
| `veto-agg-ungrounded-zero` | `vetoWarnings: ['W_AGG_UNGROUNDED']` 选择前硬否决（与 dropSources 同阶段）；十来源同 R529 champion（beta 7 / isotonic 1 swap / Platt 2）；floor 0.02（网格 42.48/42.53/42.58/**42.67**/42.54/42.41/42.25/42.11%） | **42.67**（+10.71pp，CI [8.94,12.48]，p 1.2e-10，12/68）/ **46.90**（+11.64pp，CI [9.79,13.52]，p 3.16e-12，10/70）/ **40.54**（+7.52pp，CI [5.85,9.15]，p 8.22e-13，15/84）；0 malformed，dup 76→3，图表 2,210，fallback 5 | 全过 → **champion** |
| `source-ensemble-calibration-zero` | 九来源冻结集成（model/add-channel/replace/aggregate/filter/coerce = `[platt, beta]`，axis = `[platt, isotonic, beta]`，transform = `[platt, platt]`，shape = `[platt, isotonic, platt]`，swap 保留 isotonic）；floor 0.02（网格 42.08/42.13/42.18/**42.27**/42.18/42.01/41.96/41.86%） | 42.27 / 46.66 / 40.35；dup 3，图表 2,210，fallback 5 | promotion 失败（46.66 ≤ 46.80，差 0.14pp）→ 关闭 |
| `expected-f1-cutoff-zero` | `expectedF1Cutoff: true`，无 floor，`p·(k+S_total) > S` 逐候选截断 | 41.98 / 45.79 / 39.31；dup 3，图表 1,938，chosen 1,935，fallback 2 | promotion（45.79 ≤ 46.80、41.98 < 42.18）与 test（39.31 < 39.99）双失败 → 关闭 |

champion 重定为 **chat-dev 42.67% / chat-test 40.54% / reasoner-dev 46.90% F1@3**（+0.19 / +0.05 / +0.10pp）；四 roster：full 42.67/46.90，preserve 34.02/40.34，preserve-score 37.62/44.21，model-rerank 36.12/39.36；test 来源 model 1,254 / swap 196 / aggregate 193 / axis 147 / add-channel 139 / replace 123 / mirror 68 / shape 50 / coerce 28；closed 43→**45**（text2viz 20/45）；组合池语义 oracle 82.27 / 79.23 / 82.67（oracle 差距 39.60 / 38.69 / 35.77pp）。**仍非 SOTA**：Step-Text2Vis 81.50（−38.83 / −40.96 / −34.60pp）、GPT-4o prompting 58.96（−16.29 / −18.42 / −12.06pp）、GPT-4o `-Step` F1@5 60.78（−18.11 / −20.24 / −13.88pp）。**读回审计**：三新字段在 `fitted-policy.json` 与 `fit-report.json` 一致携带，无需代码修复；记 ensemble 同型成员（beta 回退 Platt）使 Platt 权重放大的卫生项。**下一步反超路径**（veto champion 基上并行三臂）：① 否决组合与确定性单检查点（`W_AGG_UNGROUNDED` 与 `W_FILTER_UNGROUNDED`、`W_UNGROUNDED` 的组合阈值/次序）；② 否决 × 集成组合（ensemble 置于 veto 预过滤之后，验证 0.14pp 差距能否被否决门抵消）；③ 否决后重校准或 Venn-Abers（剩余池上重校准）。剩余约 **1–3 轮 / 1–3 h / 每臂嵌入 ≤¥0.05（不含 D1）**；产品成熟度 100% / ready-to-publish（npm 不发布）。


## 41. R531 预注册：否决范围、去重集成与否决感知校准三臂

R530 champion 为 chat-dev 42.67% / chat-test 40.54% / reasoner-dev 46.90% F1@3（组合池语义 oracle 82.27 / 79.23 / 82.67，oracle 差距 39.60 / 38.69 / 35.77pp）。R531 在同一提交并行三臂，继续「排序兑现」的决策层主题：`veto-all-ungrounded-zero`（把硬否决扩到全部三个无据告警码 `W_UNGROUNDED`/`W_AGG_UNGROUNDED`/`W_FILTER_UNGROUNDED`）；`veto-ensemble-zero`（按来源集成置于 `W_AGG_UNGROUNDED` 否决门后，`chooseSourceEnsemble` 按 `sameCalibrator` 去重，修复 R530 审计的重复成员问题）；`veto-aware-calibration-zero`（`vetoAwareCalibration: true`，全部校准器只在通过否决门的行的 OOF 分数上拟合，匹配选择期实际分布）。文献扫描（Selective Conformal Risk Control arXiv:2512.12844、共形 top-k FDR 控制 crBH arXiv:2612.43268、OpenML 校准-选择研究 2026、Manokhin 与大/小数据校准基准、DARTS CVPRF 2026）记于主仓 `docs/guide/97-veto-scope-and-conditional-calibration.md`。门槛：reasoner-dev > 46.90% 且 chat-dev OOF ≥ 42.37%；chat test ≥ 40.04%、0 malformed、重复字段 ≤3；每臂嵌入 ≤¥0.05、零模型调用；失败臂关闭为 text2viz lever，多臂通过取 reasoner-dev 最高。四文件四维覆盖 100，等待 Runner 读回。

## 42. R531 读回：三臂均未过 46.90% promotion，champion 不变；否决是精度旋钮而非广度旋钮

三臂自 head `02085b46`（提交 `5e347b6b`）并行派发，均 success、各 ¥0.0171、零模型调用（本轮 ¥0.0513，累计 ¥24.7862）：

| 臂 | 运行（耗时） | floor | chat-dev OOF | reasoner-dev | chat test | dup | 判定 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| `veto-all-ungrounded-zero` | `53241368470`（332s） | 0.12 | 38.97% | 42.55% | 35.89% | 33 | promotion 与 test 双失败 → 关闭 |
| `veto-ensemble-zero` | `53241385416`（388s） | 0.02 | 42.41% | 46.86% | 40.56% | 3 | dev/chat-dev/test 过，promotion 差 0.04pp → 关闭 |
| `veto-aware-calibration-zero` | `53241403056`（342s） | 0.02 | 42.50% | 46.80% | 40.59% | 3 | dev/chat-dev/test 过，promotion 差 0.10pp → 关闭 |

三条结论（详见 `readings/531-nvbench/outcome.json` 与主仓 `docs/guide/97-veto-scope-and-conditional-calibration.md`）：① 把否决扩到 `W_UNGROUNDED`/`W_FILTER_UNGROUNDED` 会把选择器推到 floor 0.12、fallback 91、dup 33，chat-dev 掉到 38.97%——只有 `W_AGG_UNGROUNDED` 是选择性切片；② `sameCalibrator` 去重在 veto-ensemble 生效（`shape=[platt, isotonic]`、`transform` 单 `platt`），chat test 40.56% 为迄今最高，但 46.86% 仍差 0.04pp；③ 否决感知校准剔除 2,972 行后 OOF log-loss 升到 0.09673，chat 读数 42.50/40.59 略高于 champion、reasoner-dev 46.80% 反而低 0.10pp。champion 保持 42.67 / 40.54 / 46.90（oracle 82.27 / 79.23 / 82.67，差距 39.60 / 38.69 / 35.77pp）；关闭杠杆 45 → 48（text2viz 23/48）。下一步 R532：条件性/分级否决（软折扣或第二段门槛）、否决×集成×否决感知组合臂（`ENSEMBLE_LOSS_MARGIN` 入网格）、crBH rank-calibrated FDR top-k 保底选择臂（先证 k=3 不空选）。仍 Runner 零模型调用 + 每臂嵌入 ≤¥0.05；剩余约 1–3 轮 / 1–3 h（不含 D1）。CI：预注册 head 与 CI 补记提交两次因 v8 覆盖率下 2 worker 的 `onTaskUpdate` RPC 60s 上限失败（585 文件全过、0 测试失败），`vitest.config.ts` 改单 worker（`dd3b5410`→远端 `5db824bd`，CI `53247008161` 全绿，20m21s）并把 `quality gates` timeout 提到 40 分钟（远端 `783e3743`，CI `53249281616` 全绿）。

## 43. R532 预注册：分级否决、否决×集成×否决感知组合、拟合集成保证金

R531 三臂（全告警否决 42.55/35.89、去重集成 46.86/40.56、否决感知校准 46.80/40.59）均未跨过 46.90% 门槛且只在 ±0.1pp 摆动，R532 回到 champion 基（`veto-agg-ungrounded-zero` 42.67/40.54/46.90）并行三臂（提交 `57d62f00` → 远端 `34c2adfa`，run `53254738768` / `53254754397` / `53254763378`）：

| 臂 | 机制 | 检验的问题 |
| --- | --- | --- |
| `veto-graded-zero` | `W_AGG_UNGROUNDED` 硬否决 + `vetoPenalties { W_UNGROUNDED: 0.5, W_FILTER_UNGROUNDED: 0.5 }`（选择概率乘最小因子，等价第二段门槛 floor/0.5） | 两条非选择性无据码该忽略（champion）还是硬否决（R531 全否决失败）之间存在更优中间态吗 |
| `veto-ensemble-aware-zero` | `best-ensemble`（去重）+ `W_AGG_UNGROUNDED` + `vetoAwareCalibration: true` | R531 两条近失的增益能否相加 |
| `veto-ensemble-margin-zero` | `best-ensemble` + `vetoWarnings: W_AGG_UNGROUNDED` + `ensembleMargin: 'fit'`（网格 [0.002,0.005,0.01,0.02] 按行加权 OOF log-loss argmin，平局取小） | 把写死的 `ENSEMBLE_LOSS_MARGIN=0.005` 换为预注册网格拟合是否改善排序兑现 |

文献扫描见主仓 `docs/guide/98-graded-veto-and-fitted-ensemble-margin.md`（arXiv:2605.19369 加权 Platt 校准、SMART ICML 2026 arXiv:2506.23492、arXiv:2611.01512 弃权审计、arXiv:2512.12844 选择性 CRC、OpenML 校准-选择政策、Manokhin arXiv:2601.19944、crBH arXiv:2612.43268）。门槛：promotion reasoner-dev > 46.90% 且 chat-dev OOF ≥ 42.37%；test chat ≥ 40.04%、0 malformed、dup ≤3；每臂嵌入 ≤¥0.05、零模型调用。四文件覆盖 100/100/100/100（195 测试），全部门禁通过。

## 44. R532 读回：`veto-ensemble-aware-zero` 以 46.91% 过岗成为新 champion（42.47 / 40.56 / 46.91）；关闭杠杆 50

三臂自 head `34c2adfa`（提交 `57d62f00`）并行派发，均 success、各 ¥0.0171、零模型调用（本轮 ¥0.0513，累计 ¥24.8375）：

| 臂 | 运行（耗时） | floor | chat-dev OOF | reasoner-dev | chat test | dup | 判定 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| `veto-graded-zero` | `53254738768`（390s） | 0.02 | 41.83% | 45.32% | 39.32% | 3 | promotion 与 test 双失败 → 关闭 |
| `veto-ensemble-aware-zero` | `53254754397`（312s） | 0.02 | 42.47% | **46.91%** | **40.56%** | 3 | 全门槛通过（46.91 > 46.90、42.47 ≥ 42.37、40.56 ≥ 40.04）→ **新 champion** |
| `veto-ensemble-margin-zero` | `53254763378`（331s） | 0.02 | 42.28% | 46.66% | **40.72%**（迄今最高） | 3 | promotion 失败 → 关闭 |

三条结论（详见 `readings/532-nvbench/outcome.json` 与主仓 `docs/guide/98-graded-veto-and-fitted-ensemble-margin.md`）：① 0.5 梯度否决使两非选择性无据码在任意强度下都不如忽略（对 R530 champion −0.84 / −1.58pp）；② 去重集成 + 否决感知校准组合越过门槛，但仅 +0.01pp reasoner-dev、chat-dev −0.20pp，是噪声级近 tie 基线；③ 保证金按 OOF log-loss 拟合选最宽 0.02 反而降 reasoner-dev 0.25pp 并抬高 chat test 至 40.72%——校准损失与 top-3 选择不对齐。champion：42.47 / 40.56 / 46.91；oracle 82.27 / 79.23 / 82.67（差距 39.80 / 38.67 / 35.76pp）；关闭杠杆 48 → 50（text2viz 25/50）。SOTA 差距：Step-Text2Vis 81.50 F1@3 −39.03 / −40.94 / −34.59pp，GPT-4o prompting 58.96 −16.49 / −18.40 / −12.05pp，GPT-4o + `-Step` F1@5 60.78 −18.31 / −20.22 / −13.87pp。下一步 R533：零调用拆分 oracle 损失（池不含 vs 池含未选中），据此选生成侧编辑算子（竖直轴/排序/筛选，零调用）或冻结强模型端到端对比臂；提升门槛提到 ≥0.5pp 退出噪声带。仍 Runner 零模型调用 + 每臂嵌入 ≤¥0.05；剩余约 1–3 轮 / 1–3 h（不含 D1）。CI：预注册 head CI `53254729940` 与读回提交 `7b6bc4b1`（远端 `0df702c6`）CI `53256152103` 再失败于同一 `onTaskUpdate` ×2（585 文件 / 14,851 测试全过、0 失败，566.11s，channel 75.7s、fit-gvs 80.8s）；修复提交 `523a4b07`（远端 `bd72d9a7`）为 `fit-gvs` 增加 `--iterations <n>`（默认仍 `POLICY_ITERATIONS = 50`）并把两个重夹具缩至 channel 17.9s、fit-gvs 27.5s，CI `53258426785` **全绿**（14m18s，全量 301.67s，585 文件 / 14,851 测试，0 errors）。


## 45. R533 预注册：候选池补齐（colour-any / size-any）与 filter 合成波

R532 champion `veto-ensemble-aware-zero`（42.47 / 40.56 / 46.91）只是 0.01pp 近 tie，选择层进入噪声带；R533 按 R532 读回的下一步回到池面，用零调用 `atomsOf` atom-diff 对三臂不可达金标定位：chat-dev 133 / reasoner-dev 130 缺口，50 / 44 只差 `transform`，17 / 16 只差一个 `color`/`size`，其余多面差异暂不声称。

| 模式 | 机制 | cap |
| --- | --- | ---: |
| `complete` | composed 前缀 + 第三波 `colour-any`（每个未用 category 列，忽略 grounding）与 `size-any`（point 的 count/sum/mean，每个未用 quantitative 列），round-robin 两族，过 `isTemplateChart` | 200 |
| `complete-filter` | 在 complete 上叠加第四波 filter 合成：grounded quantitative 数值 cue、升序 `range`（between A and B）、命中列示例值的 `oneOf`、数字列表 number/string `oneOf`；对每个基座生成 append 与 replace 两种 transform | 260 |

零调用词法 oracle 预估：chat-dev 617→638→643、reasoner-dev 620→636→639、chat test 598→613→621；实现为 `eval/nvbench2/core/pool-complete.ts` + `core/pool-mode.ts`（`enumeratePoolFor`），`fit-gvs`/`replay-gvs`/workflow 增 `complete`、`complete-filter` 选项，来源沿用 `add-channel`/`filter` 以保持冻结特征与策略兼容。文献扫描（主仓指南 99）：CACC arXiv:2610.32235（raw vs selectable coverage）；PoolDPP arXiv:2611.25003 / DSR（多样性延后，近变体 gold 与 R525 overlap 折扣经验相悖）；VegaChat arXiv:2601.15385；arXiv:2605.00800。两臂自提交 `13f2c447`（远端 `c0ee6aef`）并行派发 `veto-ensemble-aware-zero` × `{complete, complete-filter}`；门槛上调 0.50pp 退出噪声带：promotion `reasoner-dev > 47.41%` 且 `chat-dev OOF ≥ 42.97%`，test `chat ≥ 41.06%`、0 malformed、dup ≤3、每臂嵌入 ≤¥0.05、零模型调用；失败关闭为 text2viz 杠杆。四文件覆盖 100/100/100/100（220 测试），门禁全过。


## 46. R533 读回：池 oracle 升至 86.13% 但 top-3 双降，两臂关闭；champion 不变；关闭杠杆 52

两臂自 head `c0ee6aef`（提交 `13f2c447`）并行派发，均 success、各 ¥0.0171、零模型调用（本轮 ¥0.034225，累计 ¥24.871725）：

| 臂 | 运行（耗时） | fit 行 / 正例 | floor | chat-dev OOF | reasoner-dev | chat test | dup | 池 oracle（chat-dev / reasoner-dev / chat test） | 判定 |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- |
| `complete` | `53264291826`（352s） | 81,645 / 2,179 | 0.02 | 42.08% | 46.50% | 39.85% | 3 | 85.20% / 85.07% / 81.62% | promotion 与 test 双失败 → 关闭 |
| `complete-filter` | `53264307119`（629s） | 94,825 / 2,214 | 0.02 | 42.31% | 46.34% | 40.11% | 3 | 86.13% / 85.60% / 82.83% | promotion 与 test 双失败 → 关闭 |

三条结论（详见 `readings/533-nvbench/outcome.json`、主仓 `docs/guide/99-completed-candidate-pool-and-filter-wave.md` 与 §33 读回）：① 候选池确实扩容但 top-3 选择反降（对 champion −0.39 / −0.41 / −0.71pp 与 −0.16 / −0.57 / −0.45pp），仅 117 张 add-channel 与 6 张 filter 进入 test 输出——raw oracle coverage ≠ selectable coverage（arXiv:2610.32235 接口税在 filter 族同样成立）；② 全局 Platt OOF log-loss 改善（0.07434 / 0.06599 vs champion 0.09673）而 top-3 更差，校准损失与选择目标第三次错位；③ 门槛上调 0.50pp 后无一臂接近（差距 ≥0.9pp），「加候选 / 加特征」边际路线进入平台。champion 仍 `veto-ensemble-aware-zero`（42.47 / 40.56 / 46.91）；oracle 差距 39.80 / 38.67 / 35.76pp；关闭杠杆 50 → 52（text2viz 27/52）。SOTA 差距不变：Step-Text2Vis 81.50 F1@3 −39.03 / −40.94 / −34.59pp，GPT-4o prompting 58.96 −16.49 / −18.40 / −12.05pp，GPT-4o + `-Step` F1@5 60.78 −18.31 / −20.22 / −13.87pp。下一步 R534：生成质量侧定向重排/算子 + 区分新增候选与 model 图表的判别信号，或冻结强模型（DeepSeek reasoning）端到端对比臂（先预注册）。仍 Runner 零模型调用/受控调用 + 每臂嵌入 ≤¥0.05；剩余约 1–2 轮 / 1–2 h / 每臂嵌入 ≤¥0.05（不含 D1）。CI：预注册 head `c0ee6aef` CI `53264179853` 被读回推送取消；读回提交 `d3289235` CI `53265967412` 单元测试通过（7m12s）后失败于 `Eval coverage ratchet`（两新池模块未入 `eval/coverage-ledger.json`）；修复提交 `79c71ba0`（远端 `a9684a0c`）补记两条（100/100/100/100），CI `53267853333` **全绿**（18m07s，quality gates 16m09s），Pages `53267853347` 与 docs POC `53264224208` / `53265981363` / `53267877541` 均 success。


## 47. R534 预注册：support 21 维 + query-relative 48 维特征块（242 维 channel 基）

R533 两臂虽把 `complete-filter` 池 oracle 推至 86.13 / 85.60 / 82.83%，但 top-3 反降；R534 保持最优池与 champion `veto-ensemble-aware-zero`（42.47 / 40.56 / 46.91）基座，直接攻排序面。零调用诊断：冻结 `complete-filter` 池 + 词法 grounding + R533 冻结策略，oracle 643/750=85.73%，top-3 500=66.67%，**oracle 命中但 top-3 漏选 143 题**；最佳金标 raw 排名 4–10 名 73、11–30 名 39、31+ 名 26（floor 下 2、不合格 2）；漏选金标来源 shape 26 / axis 27 / add-channel 32 / replace 16 / aggregate 16 / transform 9 / filter 7 / model 6，top-3 槽位由 model 1,478 / swap 210 主导；金标均值 `modelAuthored` 0.043 vs top1 0.820、`sourceAddChannel` 0.230 vs 0.007、`sourceShape` 0.187 vs 0、p 0.4218 vs 0.5220；107/143（74.8%）特征签名碰撞（平均 6.26）、32 特征向量相同、67 与 top1 同 `originRank`。

| 块 | 维度 | 内容 |
| --- | ---: | --- |
| `SUPPORT_FEATURES` | 21 | `yRaw/yCount/ySum/yMean`、`thetaRaw/thetaCount/thetaSum/thetaMean`、`sizePresent`、`sizeMention/xMention/yMention/thetaMention/colorMention`、`hasFilter`、`filterLiteralSupport`（字面量命中比例，无字面量 0.5）、`filterFieldMention`、`markPhrase`（bar/line/point/rect/arc/boxplot 短语）、`rawWhenNoAggCue`、`coveredMass`（去重字段质量占比）、`missesStrongest`（最强 mention ≥0.8 未使用） |
| `QUERY_RELATIVE_FEATURES` | 48 | `query_` + 27 channel + 21 support；在 `verdict.ok` 队列内 `(v-mean)/sd`，sd=0/空队列 0；`query` 隐含 `support` |

`CHANNEL_BASIS_FEATURES` 173 → 242（尾部追加），`channelBasisOf(..., support, query)`、`channelExtrasOf`、`scoreChannelCandidates(..., options)`；`ChannelPolicy`/`ChannelFitOptions`/`FittedChannelPolicy` 布尔 `supportFeatures`/`queryFeatures`，`channelPolicyFromJson` 校验透传，旧策略权重缺省 0 逐字节兼容；`fit-gvs` 新增 `channelTrainingSetOf(..., featureOptions)` 与两臂 `support-basis-zero` / `query-basis-zero`（champion 基 + `complete-filter`），`replay-gvs` 与 workflow 同步；指南 100 + §34。文献：GloP（查询内偏好）、BandRank（查询内排序）、AGLET arXiv:2612.18476、ReAlign arXiv:2611.15445、InvariRank arXiv:2604.27599、位置偏差 arXiv:2608.03091、Beyond the Window（DEXA 2026）、LightOn rerank，以及 LLM-as-a-Verifier arXiv:2607.05391 / Best-of-N arXiv:2602.02143 / REE-BoN arXiv:2611.37705 / Tail Competition arXiv:2610.19362 / F-GRPO arXiv:2605.12995 / CBV/AIJury arXiv:2607.10139 / NBV arXiv:2612.27573；R534 取零调用确定性半部。

本地筛选（composed 池 51,418 行 / 750 问，5 折，ridge 1e-3）：25.78 → 37.11（+model/source）→ 38.77（+support）→ 39.38（+query）→ 39.58（两者）；问内 z-score 39.76、support+z-score 39.99；ridge 1e-3/5e-4/2.5e-4 全 37.11。两臂自同一提交并行派发（pool `complete-filter`、embedding zhipu、selector channel、folds 5、resamples 10000、seed 20270101、600ms、退避 10 次/2000ms/抖动 0.5/上限 60s）；门槛与 R533 相同：promotion `reasoner-dev > 47.41%` 且 `chat-dev OOF ≥ 42.97%`，test `chat ≥ 41.06%`、0 malformed、dup ≤3、每臂嵌入 ≤¥0.05、零模型调用；失败关闭为 text2viz 杠杆。四文件覆盖 100/100/100/100（定向 v8 实测），仍剩余约 1–2 轮 / 1–2 h（不含 D1）。


## 48. R534 读回：support / query-relative 两臂把三项读数推到历史最高但废于重复字段；champion 不变；关闭杠杆 54

两臂自 head `70ce8e12` 并行派发，均 success、各 ¥0.0171、零模型调用（本轮 ¥0.034225，累计 ¥24.90595）：

| 臂 | 运行（耗时） | fit 行 / 正例 | floor | chat-dev OOF | reasoner-dev | chat test | dup | 判定 |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| `support-basis-zero` | `53277291511`（1,098s） | 94,832 / 2,214 | 0.02 | 43.44% | 47.25% | 42.09% | 7 | reasoner 未过 promotion + dup 超阈 → 关闭 |
| `query-basis-zero` | `53277309730`（1,145s） | 94,825 / 2,214 | 0.03 | 44.12% | 47.81% | 43.09% | 11 | promotion 与 F1 test 均过、dup 11 超阈 → 关闭 |

三条结论（详见 `readings/534-nvbench/outcome.json`、主仓 `docs/guide/100-support-and-query-relative-features.md` 与 §34 读回）：① support 21 维 + query-relative 48 维成功把 oracle 命中兑现为 top-3：`support` 对 champion +0.97 / +0.34 / +1.53pp，`query` +1.65 / +0.90 / +2.52pp，`query-basis-zero` 三项读数均为历史最高，并是首个在 `complete-filter` 池上通过两条 promotion 门槛（reasoner-dev 47.81% > 47.41%、chat-dev 44.12% ≥ 42.97%）与 chat test F1 门槛（43.09% ≥ 41.06%）的臂；② 唯一未过项是 `duplicateGvs`（7 / 11 vs ≤3）——新特征在抬升正确候选分数的同时也抬高了「同一 field 被两个通道复用」候选的选中率（champion 仅 3），按预注册关闭规则两臂均关闭为 text2viz 杠杆；③ champion 仍 `veto-ensemble-aware-zero`（42.47 / 40.56 / 46.91）；关闭杠杆 52 → 54（text2viz 29/54，sha256 `ce0a081e…`）；oracle 仍 86.13 / 82.83 / 85.60%，差距 39.80 / 38.67 / 35.76pp。SOTA 差距不变：Step-Text2Vis 81.50 F1@3 −39.03 / −40.94 / −34.59pp，GPT-4o prompting 58.96 −16.49 / −18.40 / −12.05pp，GPT-4o + `-Step` F1@5 60.78 −18.31 / −20.22 / −13.87pp。下一步 R535：在 `query-basis-zero` 基座上预注册重复字段显式约束（duplicate-field / field-reuse 特征或惩罚、选择期抑制重复字段对），把 dup 11 压到 ≤3 同时保住历史最高读数，过岗即转 champion；并行生成质量侧定向算子。仍 Runner 零模型调用 + 每臂嵌入 ≤¥0.05；剩余约 1–2 轮 / 1–2 h / 每臂嵌入 ≤¥0.05（不含 D1）。CI：预注册 head `70ce8e12` CI `53277254145` 失败于 vitest worker `onTaskUpdate` 超时（586 文件 / 14,886 测试全过）；修复提交 `e38474ae`（远端 `975bff14`）把 fit-gvs 套件 77s 降到 29s（四维 100/100/100/100），其 CI `53279311033` 因读回推送在同一 concurrency 组被取消（cancelled）；读回提交 `95b19992`（远端 `13063f8c`）CI `53279920117` **全绿**（15m19s quality gates：单元 6m32s、eval coverage ratchet 6m29s），Pages `53279920158` 与 docs POC `53279932176` success。

## 49. R535 预注册：valid fallback —— 回退切片去重与已验证救援，在 query-basis 基座上把 dup 11 压到 0

R534 `query-basis-zero` 三项读数历史最高（44.12 / 47.81 / 43.09）却因 `duplicateGvs 11 > 3` 关闭。零调用诊断：`selectPolicy` 只接收 `verdict.ok`，重复字段是 `verifyChart` 硬错误 `E_DUPLICATE_FIELD`（dev/test gold 无重复字段），故重复字段只来自回退切片 `chosen.length === 0 ? modelCharts : chosen.map(...)`；`duplicateGvs <= selection.fallback`（champion 3≤4、support 7≤8、query 11≤13），原始回复 `duplicateBaseline` 76；且概率地板 0.03 在 751 道 test 中弃权 13 题，把问题交回未验证回复而非池内已验证候选。R535 以两枚可选布尔策略标志修复两条出口：`dedupeFallback`（回退切片剔除重复字段图，与 `E_DUPLICATE_FIELD` 同谓词；逐题 F1@3 单调不减，dup→0）与 `rescueVerified`（地板弃权时按精确 F1 增益规则对已验证候选重跑选择）；两标志进 `ChannelPolicy`/`ChannelFitOptions`/`FittedChannelPolicy`、`channelPolicyFromJson` 校验、`fitChannelPolicy` 记录、frozen/fold 策略透传、`replay-gvs.ts` 实现并报告、`fit-gvs.ts` 增臂。文献：DCCD（arXiv:2603.03305）、Good-Enough Structured Generation（NeurIPS 2025 DL4C）、Domain Knowledge Constraint Decoding（2026）、HALT-RAG（arXiv:2509.07475）与 abstention 综述（TACL 2025）、TrajSelector（EMNLP 2026 Findings）、nvBench 2.0 歧义感知互补可视化（电子学报 2026）。预注册两臂：`query-basis-dedup`（query-basis-zero 基座 + `dedupeFallback`）与 `query-basis-rescue`（+ `rescueVerified`），池 `complete-filter`、零模型调用、仅 Zhipu Embedding-3、每臂嵌入 ≤ CNY 0.05、600ms 节流 + 退避 10/2000ms/0.5/60s；promotion：reasoner-dev > 47.41%、chat-dev OOF ≥ 42.97%；test：chat test ≥ 41.06%、0 malformed、重复字段 ≤ 3；通过臂按 reasoner-dev → chat-dev OOF → chat test 排序。预测 `query-basis-dedup` ≥ 44.12 / 47.81 / 43.09 且 dup 0，过岗即取代 `veto-ensemble-aware-zero`（42.47 / 40.56 / 46.91）成为新 champion；`query-basis-rescue` 方向按实测。SOTA 差距不变（Step-Text2Vis 81.50 F1@3 −39.03 / −40.94 / −34.59pp；GPT-4o prompting 58.96 −16.49 / −18.40 / −12.05pp；GPT-4o + `-Step` F1@5 60.78 −18.31 / −20.22 / −13.87pp）；产品成熟度 100% / ready-to-publish（不发布 npm）；剩余 1–2 轮 / 1–2 h / 每臂嵌入 ≤¥0.05（不含 D1）。


## 50. R535 读回：两个 valid-fallback 臂全部过岗，champion 更替为 `query-basis-rescue`

| 臂 | 运行（耗时） | fit 行 / 正例 | floor | chat-dev OOF | reasoner-dev | chat test | dup / fallback | 判定 |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | --- |
| `query-basis-dedup` | `53286144110`（715s） | 94,821 / 2,214 | 0.03 | 44.10% | 47.71% | 43.12% | 0 / 12 | 全部门槛通过，reasoner 次席 → 非 champion |
| `query-basis-rescue` | `53286161603`（869s） | 94,821 / 2,214 | 0.03 | 44.26% | 47.74% | 43.07% | 0 / 2 | 全部门槛通过，reasoner 最高 → **champion** |

三条结论（详见 `readings/535-nvbench/outcome.json`、主仓 `docs/guide/101-valid-fallback-and-verified-rescue.md` 与 §35 读回）：① 重复字段确实只来自回退切片——`dedupeFallback` 把 `duplicateGvs` 11/7/3（query/support/champion 基座）一律压到 0 且不损排序（chat test 43.09 → 43.12%）；② 地板弃权的题确实值得救——`rescueVerified` 把 test 弃权 12 → 2，chat-dev +0.16pp、test −0.05pp；③ champion 迁至 `query-basis-rescue`，相对 `veto-ensemble-aware-zero` 增 +1.78 / +2.50 / +0.83pp（chat-dev / chat-test / reasoner-dev），关闭杠杆维持 54（text2viz 29/54），本轮 ¥0.034225、累计 ¥24.940175。CI：实现 head `e1223c54` run `53286137448` 因 242 列稠密 IRLS 在慢 1.4 倍 runner 上顶穿 worker RPC（1 条 `onTaskUpdate` 超时，测试全过），读回提交 `ef4fe694`（远端 `d5241bda`）把 `policy.ts` IRLS 改为稀疏行 + 上三角 Hessian + Cholesky + 单次 logit 增量回溯，四套拟合套件覆盖下 80s → 11.5s，四文件仍 100/100/100/100，CI `53290009151` 全绿（20m21s：quality gates 17m36s，单元测试 435s、eval coverage ratchet 450s），Pages `53290009142` 与 docs POC `53290090627` success。下一步（R536）：`rescueVerified` 单变量消融、生成期 duplicate-field 软约束 / `duplicateField` 特征入池、排序面聚合/过滤语义校准特征；仍零模型调用 + 每臂嵌入 ≤¥0.05，剩余约 1–2 轮 / 1–2 h（不含 D1）；产品成熟度 100% / ready-to-publish（不发布 npm）；仍非 SOTA（oracle 差距 41.87 / 39.76 / 37.86pp；Step-Text2Vis 81.50 F1@3 差距 −37.24 / −38.43 / −33.76pp；GPT-4o prompting 58.96 差距 −14.70 / −15.89 / −11.22pp；GPT-4o + `-Step` F1@5 60.78 差距 −16.52 / −17.71 / −13.04pp）。


## 51. R536 预注册：权重拟合目标 pairwise（RankNet）与 hybrid（BCE + RankNet）双目标

R535 champion `query-basis-rescue`（44.26 / 47.74 / 43.07，dup 0，fallback 2）距池语义 oracle（test 82.83%）仍有 39.76pp，差距位于题内排序：金标候选已验证在池中却排不进 top-3。R521 起所有臂均以 pointwise logistic 损失拟合同一 242 列基座——优化逐候选概率、不见候选配对；R534 的 48 个 query-relative 特征本为题内标准化，pointwise 目标用不上其配对结构。本轮以「权重拟合目标」为唯一新自由度：

1. **文献**：BandRank（Qin 等，arXiv:2612.36574，ICLR 2027）证明 ListMLE 平移不变使全局阈值原点漂移、pointwise BCE 把困难负例压进窄带（36% 样本挤在 0.13±0.05），双目标（排序项 + pointwise 族锚定）同底座 +5.4 nDCG@5、全池阈值迁移 +6.1pp；推理期按题均值归一化在 TREC DL 上反跌 12.4pp。Scaling Laws for Reranking（2026）显示 pairwise 在深层重排扩展性最佳。我们的 OOF 全局/分源校准器与 floor 重选即锚定层，故排序目标可直接定价。
2. **机制**：`weightObjective: 'pointwise' | 'pairwise' | 'hybrid'`（`policy.ts` 新增 `fitWeightVectorFor` / `fitPairwiseVector` / `PAIRWISE_PAIRS_PER_GROUP = 128`）。pairwise 用题组内正-负差分行 `d = x_neg − x_pos`（标签 0）的 `softplus(d·w)`，复用 R535 稀疏 Newton IRLS；等距确定性采样 ≤128 对/题；bias 保持 0、ridge 覆盖全部斜率。hybrid 把 pointwise 行与差分行合并为同一凸目标（等权），pointwise 行锚定绝对尺度、配对行磨锐题内次序。channel/fit-gvs/replay/workflow 全链路接线，旧策略逐字节不变。
3. **两臂与门槛**：`query-basis-pairwise`、`query-basis-hybrid`（同提交、池 `complete-filter`、零模型调用、每臂嵌入 ≤ ¥0.05）。promotion：reasoner-dev > 48.24% 且 chat-dev OOF ≥ 44.76%；test gate：chat test ≥ 43.57%、0 malformed、重复字段 ≤ 3；缺门槛即关闭为 text2viz 杠杆（维持 54 / text2viz 29）；通过臂按 reasoner-dev → chat-dev OOF → chat test 排序。预测：pairwise 磨锐排序、hybrid 更稳，方向不定。


## 52. R536 读回：权重目标两臂关闭，champion 不变（44.26 / 47.74 / 43.07）

| 臂 | 运行（耗时） | 校准器 | floor | chat-dev OOF | reasoner-dev | chat test | dup / fallback | 判定 |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | --- |
| `query-basis-pairwise` | `53295869602`（265s） | isotonic 0.11107 | 0.12（网格上界） | 37.25% | 41.19% | 34.23% | 0 / 2 | 未过 promotion / test → 关闭 |
| `query-basis-hybrid` | `53295885921`（297s） | Platt 0.06387 | 0.005 | 43.21% | 47.28% | 41.97% | 0 / 2 | 未过 promotion / test → 关闭 |

三条结论（详见 `readings/536-nvbench/outcome.json`、主库 §36 读回与指南 102）：① 纯 `pairwise`（RankNet）逐题平移不变，丢掉绝对尺度（较 champion 低 7.01 / 6.55 / 8.84pp），校准层无法挽回，floor 顶到网格上界 0.12；② `hybrid`（pointwise + 配对行）保住锚点（+8.95pp vs baseline）但相对 champion 仍低 1.05 / 0.46 / 1.10pp，且同基座下低于纯 pointwise（R535 dedup 44.10 / 47.71 / 43.12），配对项在 242 列特征集上无净增益；③ 按预注册两臂均关闭为 text2viz 杠杆（关闭杠杆 54 → 56，text2viz 29 → 31，sha256 `bced8416…`，`designs.json` 与计数测试同步），champion `query-basis-rescue` 不变（44.26 / 47.74 / 43.07），本轮 ¥0.034225、累计 ¥24.9744。**权重目标轴封板**；R537 方向：候选池缺口零调用诊断（oracle 82.82% 天花板）、query-relative 的 within-source 标准化诊断、按题难度分箱校准。仍零模型调用 + 每臂嵌入 ≤¥0.05，剩余约 1–2 轮 / 1–2 h（不含 D1）；产品成熟度 100% / ready-to-publish（不发布 npm）；仍非 SOTA（oracle 差距 41.87 / 39.76 / 37.86pp；Step-Text2Vis 81.50 F1@3 差距 −37.24 / −38.43 / −33.76pp；GPT-4o prompting 58.96 差距 −14.70 / −15.89 / −11.22pp；GPT-4o + `-Step` F1@5 60.78 差距 −16.52 / −17.71 / −13.04pp）。

## 53. R537 预注册：within-source 相对特征与按题难度（cohort 规模）分箱校准

R536 之后权重目标轴封板，champion `query-basis-rescue`（44.26 / 47.74 / 43.07，dup 0 / fallback 2）距池语义 oracle（86.13 / 85.60 / 82.83）仍是题内排序问题。零调用诊断给出两个未测自由度：

1. **文献**：query-level feature normalization 是 LTR 标准做法（每个 query 组内独立 z-score，XGBoost LTR / Elasticsearch LTR / 开源 `normalize_features_query_level`）；RCP（Schmidt 等，Cohere，arXiv:2609.35739）指出题内相对判断无跨题尺度、绝对等级过粗，需要校准层桥接；Per-Query Gating（arXiv:2609.22880）逐题 OOF Platt 校准 + 分桶 ECE，题间收益高度异质；查询难度估计综述（难度条件操作点）；Instinct-Reranker / BandRank 的形状-水平锚定论证（难度条件化属校准层）。
2. **机制**：① `withinSourceFeatures: boolean`（臂 `query-basis-within-source`）——48 列 `within_*`（27 通道 + 21 support）在**同题同源**的 verdict.ok cohort 内做 `(v − mean)/sd` z-score，cohort 为空或方差 0 取 0；basis 242 → 290（尾部追加、旧策略零权重逐字节不变）；channel / fit-gvs / replay / workflow 全链路接线。② `cohortBandCalibration: boolean`（臂 `query-basis-cohort-band`）——题难度 = verified cohort 规模（拟合期该题行数，replay 期 scored 中 verdict.ok 条目数）；按 dev 题目规模排序的三分位两点拟合 `cohortBandThresholds`（small / medium / large），对每个 band 以同一分源校准模式 / ≥200 行 / 跳过单类 / 沿用 hedge margin 重新拟合 `cohortSourceCalibrators[band][source]`，`applyChannelPolicy` 链 `rankBand ?? cohortSource ?? joint ?? template ?? source ?? global`，单元不足自动回退混合分源图；需要 `sourceCalibration`。`channelPolicyFromJson` 校验布尔 / 升序两数元组 / band-source 键。
3. **两臂与门槛**：`query-basis-within-source`、`query-basis-cohort-band`（同提交、池 `complete-filter`、零模型调用、每臂嵌入 ≤ ¥0.05）。promotion：reasoner-dev > 48.24% 且 chat-dev OOF ≥ 44.76%；test gate：chat test ≥ 43.57%、0 malformed、重复字段 ≤ 3；缺任一门槛关闭为 text2viz 杠杆（维持 56 / text2viz 31）；通过臂按 reasoner-dev → chat-dev OOF → chat test 排序。预测：within-source 若同族近重复不可分是缺口则正收益、否则持平（48 列相关特征靠 ridge 控制稀释）；cohort-band 若难题概率映射系统性偏斜则锐化 floor 决策，方向不做预设。


## 54. R537 读回：within-source 与 cohort-band 两臂关闭，champion 不变（44.26 / 47.74 / 43.07）

| 臂 | 运行（耗时） | 校准器 | floor | chat-dev OOF | reasoner-dev | chat test | dup / fallback | 判定 |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | --- |
| `query-basis-within-source` | `53302715895`（333s） | isotonic 0.05834 | 0.05 | 44.18% | 47.67% | 42.87% | 0 / 2 | 未过 promotion / test → 关闭 |
| `query-basis-cohort-band` | `53302732448`（300s） | Platt 0.05905（阈值 86 / 171） | 0.05 | 44.30% | 47.53% | 43.20% | 0 / 2 | 未过 promotion / test → 关闭 |

三条结论（详见 `readings/537-nvbench/outcome.json`、主库 §37 读回与指南 103）：① `within-source` 同源相对特征（48 列 `within_*`，basis 290）相对 champion 低 0.08 / 0.07 / 0.19pp（chat-dev / reasoner-dev / chat test），同源 cohort 样本小且 48 个相关列受 ridge 控制，R534 整题 query block 已覆盖主要相对信息，无新增排序信号；② `cohort-band` 按题难度（cohort 规模三分位 86 / 171，band small/medium/large）分箱分源校准相对 champion 为 +0.05 / −0.21 / +0.14pp，仅 chat test 微升、reasoner-dev 回退，现有分源校准 + floor 已吸收难度差异，未过门槛；③ 按预注册两臂均关闭为 text2viz 杠杆（关闭杠杆 56 → 58，text2viz 31 → 33，sha256 `1407a42a…`，`designs.json` 与计数测试同步），champion `query-basis-rescue` 不变（44.26 / 47.74 / 43.07），本轮 ¥0.034225、累计 ¥25.008625。**within-source 与 cohort-band 两轴封板**；R538 方向：候选池缺口零调用诊断（oracle 82.82% 天花板，拆解未进池金标缺失组合后定向扩池）、题内排序容量（特征交互 / 列表级打分 / provider-agnostic 强模型重排，先零调用筛选再按门槛定价）。仍零模型调用 + 每臂嵌入 ≤¥0.05，剩余约 1–2 轮 / 1–2 h（不含 D1）；产品成熟度 100% / ready-to-publish（不发布 npm）；仍非 SOTA（oracle 差距 41.87 / 39.76 / 37.86pp；Step-Text2Vis 81.50 F1@3 差距 −37.24 / −38.43 / −33.76pp；GPT-4o prompting 58.96 差距 −14.70 / −15.89 / −11.22pp；GPT-4o + `-Step` F1@5 60.78 差距 −16.52 / −17.71 / −13.04pp）。

## 55. R538 预注册：字面量感知 filter 合成、字段锚定池 `complete-literal` 与 filter 证据特征块

R537 之后 champion `query-basis-rescue`（44.26 / 47.74 / 43.07，dup 0 / fallback 2）距池语义 oracle（86.13 / 85.60 / 82.83）回到候选池召回与 filter 身份问题。零调用诊断（chat-dev 750 题，词法 grounding）：

1. **诊断**：`complete-filter` oracle 643/750 = 85.73%，107 缺失题；78 题金标 filter 算子 oneOf 77 / lte 17 / range 11 / gte 9；2,321 金标中 778 带 filter 且 filter 字段 95.3% 已在金标 encoding；金标值多为列示例原值拼写。
2. **文献**：FERN（arXiv:2611.14477，`val6` literal-to-table 匹配特征，BIRD dev complete@5 +7.7pp）；NIFT-SQL（arXiv:2611.12731）、arXiv:2609.20294；arXiv:2609.1556 词面偏置；arXiv:2602.18613 词法覆盖弱于 BM25；arXiv:2611.33844 / 2612.13150 / 2601.13111。
3. **机制**：① `pool-literal.ts` 字面量 filter 合成 + `complete-literal` 池（`LITERAL_POOL_MAX = 420`，第五波字段锚定 round-robin append→replace，`isTemplateChart` + `signatureOf`，source `filter`）；② `channel.ts` 8 列 `FILTER_EVIDENCE_FEATURES`（basis 290 → 298），`canonicalFilterValue` / `filterKeyOf` / `literalEvidenceOf` / `filterEvidenceOf`，`filterEvidence` flag 全链路透传，旧策略零权重逐字节不变。
4. **两臂与门槛**：`query-basis-filter-evidence`（池 `complete-filter`）、`query-basis-literal`（池 `complete-literal`），champion 基座 + `filterEvidence: true`；promotion reasoner-dev > 48.24% 且 chat-dev OOF ≥ 44.76%；test gate chat test ≥ 43.57%、0 malformed、dup ≤ 3；每臂嵌入 ≤ ¥0.05、零模型调用。本地零调用：filter-evidence 45.43 / 48.33 / 43.99，literal 45.03 / 48.73 / 44.16（基线 44.17 / 47.43 / 43.27）。


## 56. R538 读回：两臂双双过门槛，champion 移至 `query-basis-filter-evidence`（45.52 / 49.15 / 44.28）

| 臂 | 运行（耗时） | 校准器 | floor | chat-dev OOF | reasoner-dev | chat test | dup / fallback | 判定 |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | --- |
| `query-basis-filter-evidence` | `53311977678`（270s） | Platt 0.05725 | 0.08 | **45.52%** | **49.15%** | **44.28%** | 0 / 2 | 过双门槛 → 新 champion |
| `query-basis-literal` | `53311989827`（488s） | Platt 0.04542 | 0.05 | 45.28% | 48.92% | 44.31% | 0 / 2 | 过双门槛 → 次席 |

三条结论（详见 `readings/538-nvbench/outcome.json`、主库 §38 读回与指南 104）：① 8 列 `filterEvidence` 块在不变 `complete-filter` 池上独立贡献 +1.26 / +1.41 / +1.21pp（Anchored +4.11 最大正项，Any/Coverage 负权重吸收字面量数量混杂），确认缺失排序信号为候选 filter 是否问题字面量 filter；② `complete-literal` 池把 test oracle 抬升 +1.20pp（82.82% → 84.02%）但相对纯特征臂 chat-dev / reasoner-dev 回退 0.24 / 0.23pp（干扰项稀释），champion 保持 `complete-filter` 池；③ 两臂均过 promotion 与 test gate，按 reasoner-dev 排序 `query-basis-filter-evidence` 新 champion（+1.26 / +1.41 / +1.21pp vs `query-basis-rescue`），`query-basis-literal` 列次席，无臂关闭（关闭杠杆维持 58 / text2viz 33），本轮 ¥0.034225、累计 ¥25.04285。R539 方向：filter 证据扩展（跨来源交互、部分值匹配、多 filter 组合）、题内排序容量（列表级/强模型重排，provider-agnostic）、池缺口补 encoding/aggregation 字面量映射。仍零模型调用 + 每臂嵌入 ≤¥0.05，剩余约 1–2 轮 / 1–2 h（不含 D1）；产品成熟度 100% / ready-to-publish（不发布 npm）；仍非 SOTA（oracle 差距 40.61 / 38.55 / 36.45pp；Step-Text2Vis 81.50 F1@3 差距 −35.98 / −37.22 / −32.35pp；GPT-4o prompting 58.96 差距 −13.44 / −14.68 / −9.81pp；GPT-4o + `-Step` F1@5 60.78 差距 −15.26 / −16.50 / −11.63pp）。

## 57. R539 预注册：template-conditioned channel basis（6 模板 one-hot + 162 模板×channel 交互）两臂

R538 之后 champion `query-basis-filter-evidence`（45.52 / 49.15 / 44.28）。零调用审计（chat-dev 750 题）定位剩余误差在排序容量：`complete-filter` 池 oracle 643/750 = 85.73%，champion 样本内命中 526，总缺 224 = 池漏 107 + 池内选择 miss 117；117 中金标排名 4–10 46 题 / 11–30 49 / 31–60 15 / >60 6，仅 1 题在 top-3 未入选；66 题金标校准概率 < floor 0.08；veto 仅伤 8 题；raw top-1 424 < 校准 526；2,886 对金标中 1,852 对仅差 1 面、630/750 题存在 1 面金标对、390 题全部金标两两差 1 面，贪心兄弟仅 41.54%；一阶编辑仅闭合 16/107、二阶再 7 → 池召回接近饱和。离线容量实验（sklearn GroupKFold 5 折，92,511 行 f32）：299 维基座 44.78 / 47.71 / 43.58；+6 模板 one-hot 45.72 / 48.11 / 44.75；+6×27 交互（467 维）**46.72 / 49.19 / 45.06**（C 0.3–1000 平稳）；模板×query test 崩 33.62%、模板×support/within/filter/来源/基数/mark/rank 无稳定增量；HGB 47.57 / 53.75 / 45.37 需新训练器。

1. **文献**：Draco（InfoVis 2019 cardinality/偏好约束）；nvBench 2.0（arXiv:2503.12880）；arXiv:2610.31681（graph multi-valid scoring 优于同池 LLM rerank）；RenderRank 2609.35069；2607.12621；SieveVL 2611.40413；位置偏差 2608.03091；DealRank 2611.22392；MeVer 2605.24236。已关闭轴：within-source / query-relative / 模板校准 / 来源校准 / cohort-band / pairwise-hybrid；未测轴：权重层模板条件化。
2. **机制**：`channel.ts`：`TEMPLATE_STATES`（arc/rect/boxplot/point/xy/none）、`TEMPLATE_FEATURES` 6 one-hot、`TEMPLATE_CHANNEL_FEATURES` 162 乘积（state-major channel-minor）、`TEMPLATE_INTERACTION_FEATURES` 168 列追加 basis 尾部（298 → 466）；`templateMain`（仅 6 主效应）/ `templateInteractions`（6+162）互斥开关（同真抛错）；`templateStateOf` / `templateInteractionOf` / `channelExtrasOf` / `channelBasisOf` 第 11 尾参 / `scoreChannelCandidates` / `channelTrainingSetOf` / fit / policy JSON 全链路；旧策略 168 列零权重逐字节不变；`policy.ts` `solveSymmetric` 对角外提 + 内层 k 循环 4 路展开（数值相同，消除 467 维 v8 覆盖率计数 int32 溢出）。
3. **两臂与门槛**：`query-basis-template-interactions`（`templateInteractions: true`）、`query-basis-template-main`（`templateMain: true`）均 champion 基座 + 池 `complete-filter`；promotion reasoner-dev > 49.65% 且 chat-dev OOF ≥ 46.02%；test gate chat test ≥ 44.78%、0 malformed、dup ≤ 3；每臂嵌入 ≤ ¥0.05、零模型调用。本地零调用：champion 45.43 / 48.33 / 43.99 → interactions 46.14 / 49.74 / 45.54（floor 0.12，143 模板权重 |w|>0.05）、main 45.74 / 48.78 / 45.15（floor 0.08）；交互臂超三处预注册门槛，main 臂 chat-dev/reasoner 未达门槛、test 过门槛。



## 58. R539 读回：template-conditioned channel basis 过双门槛，champion 移至 `query-basis-template-interactions`（46.14 / 50.04 / 45.79），main 消融臂关闭（59 / text2viz 34）

| 臂 | 运行（耗时） | 校准器 | floor | chat-dev OOF | reasoner-dev | chat test | dup / fallback | 判定 |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | --- |
| `query-basis-template-interactions` | `53325613583`（447s） | Platt 0.05484 | 0.08 | **46.14%** | **50.04%** | **45.79%** | 0 / 2 | 过双门槛 → 新 champion |
| `query-basis-template-main` | `53325627041`（552s） | Platt 0.05590 | 0.08 | 45.82% | 48.77% | 44.85% | 0 / 2 | 仅过 test gate → 关闭为 text2viz 杠杆 |

三条结论（详见 `readings/539-nvbench/outcome.json`、主库 §39 读回与指南 105）：① 168 列模板块（6 one-hot + 162 模板×channel）在 filter-evidence champion 基座上把三读抬升 +0.62 / +0.89 / +1.51pp（46.14 / 50.04 / 45.79），过预注册 promotion 与 test gate，成为新 champion；② 消融臂仅 6 主效应非零（162 乘积列全 0）读 45.82 / 48.77 / 44.85，未过 promotion（chat-dev < 46.02%、reasoner-dev ≤ 49.65%）而仅过 test gate，按预注册关闭为 text2viz 杠杆（关闭杠杆 58 → 59、text2viz 33 → 34，`closed-levers.json` sha256 `d1e03da6...`），证明增量来自权重层模板条件化而非模板主效应；③ Runner 读数与离线容量实验方向一致：交互臂 133/162 template-channel 列 |w|>0.05（`template_rect__strongShare` −13.87、`template_rect__namedShare` +13.60、`template_point__binCue` +12.03 等），与离线 467 维 LR 46.72 / 49.19 / 45.06（vs 299 维 44.78 / 47.71 / 43.58）一致；本轮 ¥0.034225、累计 ¥25.077075。下一步：题内排序容量（离线 HGB 47.57 / 53.75 / 45.37 需新训练器，可预注册）、零调用筛选后的模板条件特征扩展、池召回缺口。仍零模型调用 + 每臂嵌入 ≤ ¥0.05，剩余约 1–2 轮 / 1–2 h（不含 D1）；产品成熟度 100% / ready-to-publish（不发布 npm）；仍非 SOTA（oracle 差距 39.99 / 37.04 / 35.56pp；Step-Text2Vis 81.50 F1@3 差距 −35.36 / −35.71 / −31.46pp；GPT-4o prompting 58.96 差距 −12.82 / −13.17 / −8.92pp；GPT-4o + `-Step` F1@5 60.78 差距 −14.64 / −14.99 / −10.74pp）。
