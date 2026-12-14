"""The third usability reading: deterministic gold verdicts and what the tokens cost.

Left panel: one bar per question = client steps taken in the round-360 live run, coloured by the
fixed-gold verdict; q12 (unanswerable, no tax column) took a second step and one retry to inspect
the schema and is still judged correct by the refusal rule.
Right panel: the bill decomposed by price tier from the artifact's token counts at deepseek-chat
list prices (input 2, cached 0.04, output 8 CNY per million).
The caption carries the re-graded round-359 artifact (11/12; q10 multiplied amount by quantity).
All numbers come from `readings/360/ux-live.json`, `readings/360/ux-live-summary.json` and
`readings/359/ux-live.json`.
"""
import json

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

live = json.load(open('/workspace/docs-src/readings/360/ux-live.json'))
summary = json.load(open('/workspace/docs-src/readings/360/ux-live-summary.json'))

questions = live['questions']
labels = [q['id'].split('-', 1)[1] for q in questions]
steps = [q['steps'] for q in questions]
verdicts = [q['verdict'] for q in questions]

fig, (left, right) = plt.subplots(1, 2, figsize=(12.6, 5.9), gridspec_kw={'width_ratios': [1.65, 1.0]})

ys = list(range(len(questions)))[::-1]
colors = ['#1f6feb' if v == 'correct' else '#cf222e' for v in verdicts]
left.barh(ys, steps, color=colors, height=0.62, zorder=2)
for y, q in zip(ys, questions):
    note = f"step {q['steps']}"
    if q['retries']:
        note += f", retry {q['retries']}"
    left.text(q['steps'] + 0.05, y, f"{q['verdict']}  ({note})", va='center', fontsize=7.6, color='#212529')
left.set_yticks(ys)
left.set_yticklabels(labels, fontsize=7.8)
left.set_xlim(0, 3.2)
left.set_xticks([0, 1, 2, 3])
left.set_xlabel('client steps to a terminal answer', fontsize=8.4)
left.set_title('fixed-gold verdicts: 12 correct, 0 incorrect, 0 unanswered', fontsize=10.2, loc='left', pad=10)
left.grid(axis='x', color='#e9ecef', lw=0.8, zorder=0)
left.tick_params(axis='x', labelsize=8)

s = summary['summary']
price = summary['price']
noncached = s['totalPromptTokens'] - s['totalCachedPromptTokens']
parts = [
    ('non-cached prompt', noncached, price['inputPerM'], '#1f6feb'),
    ('cached prompt', s['totalCachedPromptTokens'], price['cachedPerM'], '#9ecbff'),
    ('completion', s['totalCompletionTokens'], price['outputPerM'], '#8250df'),
]
costs = [n * p / 1e6 for _, n, p, _ in parts]
bars_y = [2.0, 1.0, 0.0]
right.barh(bars_y, costs, color=[c for *_, c in parts], height=0.58, zorder=2)
for y, (name, n, p, _), c in zip(bars_y, parts, costs):
    right.text(c + 0.0006, y, f"¥{c:.4f}  ({n:,} tok × ¥{p}/M)", va='center', fontsize=7.8, color='#212529')
right.set_yticks(bars_y)
right.set_yticklabels([name for name, *_ in parts], fontsize=8.2)
right.set_xlim(0, 0.0315)
right.set_xticks([0, 0.005, 0.010, 0.015])
right.set_xlabel('CNY per 12-question reading (list price)', fontsize=8.4)
right.set_title(f"the bill by price tier — total ¥{summary['costYuan']:.4f}", fontsize=10.2, loc='left', pad=10)
right.grid(axis='x', color='#e9ecef', lw=0.8, zorder=0)
right.tick_params(axis='x', labelsize=8)

fig.text(0.05, 0.085,
         "Judge: fixed gold, literal rules, zero model calls. Round-359 artifact re-graded: 11/12 — q10 revenue = amount × quantity (321 / 650.25 / 1420, gold 200.5 / 250.25 / 400). Round 360, same endpoint: q10 = 200.50 / 250.25 / 400.00 (correct).",
         fontsize=7.0, color='#212529')
fig.text(0.05, 0.052,
         "q12 refusal (no tax column) judged correct after 2 steps and 1 retry to inspect columns. 12 questions, 1 fixture database, 1 model, 1 run: an availability reading, not a benchmark.",
         fontsize=7.2, color='#495057')
fig.text(0.5, 0.015,
         "Source: AgentiX-E/nl2charts ux-live.yml run 49412290847 (head 54446f4f), readings/360/ux-live.json; price input 2 / cached 0.04 / output 8 CNY per million.",
         ha='center', fontsize=7.0, color='#6c757d')
fig.tight_layout(rect=(0, 0.115, 1, 1))
fig.savefig('/workspace/docs-src/charts/r360_ux_gold.png', dpi=160)
print('saved', costs)
