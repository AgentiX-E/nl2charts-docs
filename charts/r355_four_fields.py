"""Where this repository sits, per field, at the numbers `docs/benchmarks.md` carries.

Two axes, and the second one is stated rather than invented: our spend per thousand questions is
measured and in the document; no cited rival publishes a token cost, so rivals are drawn as accuracy
references and are not placed on the cost axis. A chart that put them at x=0 would say they are free.
"""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

PANELS = [
    dict(domain='Text2SQL', corpus='BIRD dev (1,534)', metric='EX',
         ours=(65.93, 20.0 / 1.532), rival=('AskData — GPT-4o, no training', 78.49, 'paper-only'),
         also=[('CHASE-SQL', 74.9), ('XiYan-SQL', 73.34), ('MSL-SQL', 66.82), ('RSL-SQL', 63.56)]),
    dict(domain='Text2Viz', corpus='nvBench 2.0 dev (750)', metric='F1@3',
         ours=(32.23, 19.72 / 1.518), rival=('nvBench 2.0 prompting baseline', 58.96, 'released'),
         also=[('Step-NL2VIS (trained)', 81.50)]),
    dict(domain='Text2Cypher', corpus='CypherBench test (2,348)', metric='EX',
         ours=(80.88, 15.74 / 2.348), rival=('CypherGuard — gpt-5.4-mini', 88.50, 'paper-only'),
         also=[('CypherSmith (trained)', 74.80), ('Cypher-RI (trained)', 69.59), ('zero-shot ceiling', 60.18)]),
    dict(domain='Text2SPARQL', corpus='Spider4SPARQL dev (1,034)', metric='EA',
         ours=(66.63, 5.70 / 1.034), rival=('SCHEMAFORGE (test, paper-only)', 64.18, 'paper-only'),
         also=[('AutoGen', 54.86), ('ReAct', 50.27), ('valueNet4SPARQL (trained)', 42.36)]),
]

def pack(entries, gap):
    """Label positions that never overlap: sort by value, then push each up past the one below it."""
    placed = []
    for name, value in sorted(entries, key=lambda entry: entry[1]):
        y = value if not placed else max(value, placed[-1][1] + gap)
        placed.append((name, y))
    return placed

fig, axes = plt.subplots(2, 2, figsize=(13.2, 8.8))
for ax, panel in zip(axes.ravel(), PANELS):
    score, cost = panel['ours']
    xmax = max(18.0, cost * 1.9)
    for name, value in panel['also']:
        ax.axhline(value, color='#9aa4b2', lw=0.8, ls=(0, (1, 3)), zorder=1)
    for name, y in pack(panel['also'], 3.4):
        ax.text(xmax * 0.985, y, name, fontsize=6.8, color='#6b7280', ha='right', va='center')
    label, value, availability = panel['rival']
    colour = '#1f6feb' if availability == 'released' else '#8250df'
    ax.axhline(value, color=colour, lw=1.6, ls='--', zorder=2)
    ax.text(xmax * 0.985, value + 2.6, f'{label} — {value:.2f}', fontsize=8, color=colour,
            weight='bold', ha='right', va='bottom')
    ax.axhline(score, color='#c1121f', lw=1.8, zorder=2)
    ax.scatter([cost], [score], s=115, color='#c1121f', zorder=4)
    ax.annotate(f'nl2charts {score:.2f} · ¥{cost:.2f}/1k', (cost, score), textcoords='offset points',
                xytext=(9, -13), fontsize=8.5, color='#c1121f', weight='bold')
    ax.set_xlim(0, xmax)
    ax.set_ylim(0, 100)
    ax.set_xlabel('cost, ¥ per 1,000 questions (ours; no rival publishes one)', fontsize=7.5)
    ax.set_ylabel(panel['metric'], fontsize=8)
    ax.set_title(f"{panel['domain']} — {panel['corpus']}", fontsize=10.5, loc='left', weight='bold')
    ax.grid(axis='y', color='#eef1f5', lw=0.8)
    for spine in ('top', 'right'):
        ax.spines[spine].set_visible(False)

fig.suptitle('Round 355 — accuracy against cost, four fields, one reading each', fontsize=12.5, x=0.012, ha='left', weight='bold')
fig.text(0.012, 0.012,
         'Sources: docs/benchmarks.md — each rival carries the split and conditions it was read under; our spend is the dispatch cost on the same page.\n'
         'Dashed grey = other cited systems (accuracy only). Dashed blue = released, dashed purple = paper-only. '
         'This is a position chart, not a head-to-head: no rival number was measured on our harness.',
         fontsize=7, color='#4b5563', va='bottom')
fig.tight_layout(rect=(0, 0.055, 1, 0.955))
fig.savefig('/workspace/r355_four_fields.png', dpi=160)
print('ok')
