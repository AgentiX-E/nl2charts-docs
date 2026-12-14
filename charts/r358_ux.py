"""The first usability reading, drawn from the artifact the instrument wrote.

Every number comes from `readings/358/ux-readings.json`. The point of the right panel is the
gap between client steps and model calls: question 12 costs the client two steps and the server
eight provider calls, which is the invisible work a step count alone would miss.
"""
import json

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

BASE = '/workspace/docs-src/readings/358/ux-readings.json'
data = json.load(open(BASE))
questions = data['questions']
probes = data['probes']

colours = {'ok': '#1f6feb', 'recovered': '#d97706', 'failed': '#a4241a', 'unavailable': '#6c757d'}

fig, (left, right) = plt.subplots(1, 2, figsize=(12.4, 5.0), gridspec_kw={'width_ratios': [1.55, 1.0]})

labels = [q['id'].split('-', 1)[1] for q in questions]
xs = range(len(questions))
steps = [q['steps'] for q in questions]
left.bar(xs, steps, width=0.62, color=[colours[q['outcome']] for q in questions], zorder=2)
for x, q in zip(xs, questions):
    label = f"{q['providerCalls']}" if q['providerCalls'] > 1 else ''
    if label:
        left.text(x, q['steps'] + 0.08, label, ha='center', va='bottom', fontsize=8.4,
                  color=colours[q['outcome']], weight='bold')
left.set_xticks(list(xs))
left.set_xticklabels(labels, rotation=55, ha='right', fontsize=7.6)
left.set_ylim(0, 2.9)
left.set_yticks([0, 1, 2])
left.set_ylabel('client steps to a terminal answer')
left.set_title('twelve questions, one database: client steps', fontsize=10.5, loc='left')
left.grid(axis='y', color='#e9ecef', lw=0.8, zorder=0)
for key, name in [('ok', 'ok (first try)'), ('recovered', 'recovered'), ('failed', 'failed')]:
    left.bar([], [], color=colours[key], label=name)
left.legend(fontsize=7.8, frameon=False, loc='upper left', bbox_to_anchor=(0.0, 0.93), ncol=1)
left.annotate('numbers above 2-step bars are provider calls;\nq12 spends 8 provider calls across 2 client steps',
              xy=(11, 2.02), xytext=(4.7, 2.32), fontsize=7.6, color='#495057',
              arrowprops={'arrowstyle': '->', 'color': '#495057', 'lw': 1.0})

probe_labels = [p['id'].replace('probe-', '') for p in probes]
ys = range(len(probes))
right.barh(list(ys), [p['steps'] for p in probes], height=0.55,
           color=[colours[p['outcome']] for p in probes], zorder=2)
for y, p in zip(ys, probes):
    right.text(p['steps'] + 0.05, y, f"{p['outcome']} · tools {p['toolCalls']}", va='center', fontsize=8,
               color='#343a40')
right.set_yticks(list(ys))
right.set_yticklabels(probe_labels, fontsize=8.2)
right.invert_yaxis()
right.set_xlim(0, 3.6)
right.set_xticks([0, 1, 2]
)
right.set_xlabel('client steps')
right.set_title('five failure paths', fontsize=10.5, loc='left')
right.grid(axis='x', color='#e9ecef', lw=0.8, zorder=0)

fig.suptitle('Round 358 — the first usability reading: 14 steps over 12 questions, 2 client retries, 8 failure paths',
             fontsize=11.4, x=0.01, ha='left')
fig.subplots_adjust(left=0.07, right=0.985, top=0.86, bottom=0.23, wspace=0.28)
fig.savefig('/workspace/docs-src/charts/r358_ux.png', dpi=170)
