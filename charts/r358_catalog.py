"""The catalog arm against the corpus arm, drawn from the paired reading.

Every number comes from `readings/358/catalog-summary.json` (the artifact's summary fields with
per-case rows omitted). The two bars are execution accuracy on the same questions, same commit,
same model and same maxRows; the marker on each bar is that arm's payload proof of which schema
answered (`server` catalog vs `caller` corpus schema).
"""
import json

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

BASE = '/workspace/docs-src/readings/358/catalog-summary.json'
data = json.load(open(BASE))
arms = {arm['arm']: arm for arm in data['arms']}
paired = data['paired']

fig, (left, right) = plt.subplots(1, 2, figsize=(12.2, 4.8), gridspec_kw={'width_ratios': [1.0, 1.35]})

for i, name in enumerate(['catalog', 'corpus']):
    arm = arms[name]
    acc = arm['accuracy'] * 100
    low, high = arm['wilson']['low'] * 100, arm['wilson']['high'] * 100
    colour = '#1f6feb' if name == 'catalog' else '#495057'
    left.bar([i], [acc], width=0.55, color=colour, zorder=2)
    left.errorbar([i], [acc], yerr=[[acc - low], [high - acc]], fmt='none', ecolor='#343a40', capsize=5, zorder=3)
    left.text(i, high + 1.6, f"{arm['passed']}/{arm['total']}\n{acc:.2f}%", ha='center', va='bottom', fontsize=9, weight='bold')
    sources = ', '.join(f'{k}:{v}' for k, v in arm['observedSources'].items())
    left.text(i, 2.0, f"schemaSource {sources}", ha='center', va='bottom', fontsize=7.8, color='white', rotation=90)

left.set_xticks([0, 1])
left.set_xticklabels(['catalog\n(database schema)', 'corpus\n(shipped schema)'], fontsize=9)
left.set_ylim(0, 100)
left.set_ylabel('execution accuracy (%)')
left.set_title(f"two arms, {data['evaluated']} questions, {data['model']}", fontsize=10.5, loc='left')
left.grid(axis='y', color='#e9ecef', lw=0.8, zorder=0)

cells = [('both right', paired['both'], '#1f6feb'), ('only catalog', paired['onlyCatalog'], '#1f6feb'),
         ('only corpus', paired['onlyCorpus'], '#495057'), ('neither', paired['neither'], '#adb5bd')]
names = [c[0] for c in cells]
values = [c[1] for c in cells]
bars = right.barh(range(len(cells)), values, color=[c[2] for c in cells], height=0.58, zorder=2)
for y, value in zip(range(len(cells)), values):
    right.text(value + max(values) * 0.012, y, str(value), va='center', fontsize=8.6)
right.set_yticks(range(len(cells)))
right.set_yticklabels(names, fontsize=8.4)
right.invert_yaxis()
right.set_xlabel('questions')
right.set_xlim(0, max(values) * 1.35)
right.grid(axis='x', color='#e9ecef', lw=0.8, zorder=0)
right.set_title('the pairing', fontsize=10.5, loc='left')
sign = '+' if paired['deltaPp'] >= 0 else ''
right.text(0.98, 0.06,
           f"corpus - catalog {sign}{paired['deltaPp']:.2f}pp\nMcNemar p = {paired['p']:.4f}\nverdict: {data['verdict']}",
           transform=right.transAxes, ha='right', va='bottom', fontsize=8.6,
           bbox={'boxstyle': 'round,pad=0.45', 'facecolor': '#f8f9fa', 'edgecolor': '#ced4da'})

fig.suptitle('Round 358 — the product path against the corpus schema: does the catalog answer as well?',
             fontsize=11.4, x=0.01, ha='left')
fig.subplots_adjust(left=0.08, right=0.985, top=0.84, bottom=0.16, wspace=0.3)
fig.savefig('/workspace/docs-src/charts/r358_catalog.png', dpi=170)
