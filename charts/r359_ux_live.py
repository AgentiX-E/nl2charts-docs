"""The live usability reading against the scripted one, drawn from both instruments' artifacts.

Every number comes from `readings/358/ux-readings.json` (offline scripted host) and
`readings/359/ux-live.json` (live deepseek-chat agent choosing tools). The right panel keeps the
provider-call column visible: the live agent takes fewer client steps and zero retries but pays one
extra model turn per question to summarise the tool result, which is the cost a step count hides.
"""
import json

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

scripted = json.load(open('/workspace/docs-src/readings/358/ux-readings.json'))
live = json.load(open('/workspace/docs-src/readings/359/ux-live.json'))

questions = scripted['questions']
scripted_steps = {q['id']: q['steps'] for q in questions}
live_steps = {q['id']: q['steps'] for q in live['questions']}
ids = [q['id'] for q in questions]
labels = [qid.split('-', 1)[1] for qid in ids]

fig, (left, right) = plt.subplots(1, 2, figsize=(12.6, 5.0), gridspec_kw={'width_ratios': [1.7, 1.0]})

xs = range(len(ids))
width = 0.38
left.bar([x - width / 2 for x in xs], [scripted_steps[q] for q in ids], width=width,
         color='#6c757d', label='offline scripted host (round 358)', zorder=2)
left.bar([x + width / 2 for x in xs], [live_steps[q] for q in ids], width=width,
         color='#1f6feb', label='live agent (round 359)', zorder=2)
left.set_xticks(list(xs))
left.set_xticklabels(labels, rotation=55, ha='right', fontsize=7.6)
left.set_ylim(0, 2.7)
left.set_yticks([0, 1, 2])
left.set_ylabel('client steps to a terminal answer')
left.set_title('twelve questions, one database: client steps', fontsize=10.5, loc='left')
left.grid(axis='y', color='#e9ecef', lw=0.8, zorder=0)
left.legend(fontsize=7.8, frameon=False, loc='upper left', bbox_to_anchor=(0.0, 1.0), ncol=2)
left.text(0.0, 1.38, 'the live agent also answered q12 (no tax column) in one ask_question turn;\nthe scripted model exhausted repairs and failed',
          fontsize=7.4, color='#495057')

metrics = ['steps', 'tool calls', 'retries', 'provider calls']
scripted_vals = [
    scripted['summary']['totalSteps'],
    scripted['summary']['totalToolCalls'],
    scripted['summary']['totalRetries'],
    scripted['summary']['totalProviderCalls'],
]
live_vals = [
    live['summary']['totalSteps'],
    live['summary']['totalToolCalls'],
    live['summary']['totalRetries'],
    live['summary']['totalProviderCalls'],
]
ys = list(range(len(metrics)))
right.barh([y + width / 2 for y in ys], scripted_vals, height=width, color='#6c757d', zorder=2)
right.barh([y - width / 2 for y in ys], live_vals, height=width, color='#1f6feb', zorder=2)
for y, s_val, l_val in zip(ys, scripted_vals, live_vals):
    right.text(s_val + 0.5, y + width / 2, str(s_val), va='center', fontsize=8, color='#495057')
    right.text(l_val + 0.5, y - width / 2, str(l_val), va='center', fontsize=8, color='#1f6feb', weight='bold')
right.set_yticks(ys)
right.set_yticklabels(metrics, fontsize=8.6)
right.invert_yaxis()
right.set_xlim(0, 46)
right.set_xlabel('total over the twelve questions')
right.set_title('total work: fewer steps, more model turns', fontsize=10.5, loc='left')
right.grid(axis='x', color='#e9ecef', lw=0.8, zorder=0)


fig.suptitle('Round 359 — the live agent over the MCP host: 12 questions, 12 tool calls, 0 retries, ¥0.0302\nlive tokens: 55,982 prompt (49,280 cached, 88.0%) / 1,857 completion; list price at deepseek-chat',
             fontsize=11.0, x=0.01, ha='left')
fig.subplots_adjust(left=0.07, right=0.985, top=0.79, bottom=0.23, wspace=0.30)
fig.savefig('/workspace/docs-src/charts/r359_ux_live.png', dpi=170)
print('wrote r359_ux_live.png')
