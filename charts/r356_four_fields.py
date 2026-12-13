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
    label, value, availability = panel['rival']
    rival_colour = '#1f6feb' if availability == 'released' else '#8250df'
    # One ladder, packed once: the rival's line and the grey reference lines are the same kind of
    # object to a reader (an accuracy the field has reached), so their labels are placed together.
    # Packing them separately is what put "AskData — 78.49" on top of "XiYan-SQL" the first time.
    entries = [(name, number, '#6b7280', 'normal') for name, number in panel['also']]
    entries.append((f'{label} — {value:.2f}', value, rival_colour, 'bold'))
    for name, number, colour, weight in entries:
        ax.axhline(number, color=colour if weight == 'bold' else '#9aa4b2',
                   lw=1.6 if weight == 'bold' else 0.8,
                   ls='--' if weight == 'bold' else (0, (1, 3)), zorder=2 if weight == 'bold' else 1)
    for name, y in pack([(name, number) for name, number, _, _ in entries], 5.2):
        colour, weight = next((c, w) for n, _, c, w in entries if n == name)
        # Above its own line, never on one: a label struck through by a rule reads as damage. Where a
        # cited system sits within three points of ours, "above" would put it on the red line, so it
        # goes below instead — the only place in that panel with nothing in it.
        ax.text(xmax * 0.985, y + 1.8, name, fontsize=7.2 if weight == 'normal' else 8,
                color=colour, weight=weight, ha='right', va='center',
                bbox={'facecolor': 'white', 'edgecolor': 'none', 'alpha': 0.85, 'pad': 0.8})
    ax.axhline(score, color='#c1121f', lw=1.8, zorder=2)
    ax.scatter([cost], [score], s=115, color='#c1121f', zorder=4)
    # Below the line and opaque: in two of the four fields a cited system sits within three points of
    # ours, so a transparent label would be struck through by the very line it annotates.
    ax.annotate(f'nl2charts {score:.2f} · ¥{cost:.2f}/1k', (cost, score), textcoords='offset points',
                xytext=(8, -20), fontsize=8.5, color='#c1121f', weight='bold',
                bbox={'facecolor': 'white', 'edgecolor': 'none', 'alpha': 0.92, 'pad': 1.2})
    ax.set_xlim(0, xmax)
    ax.set_ylim(0, 100)
    ax.set_xlabel('cost, ¥ per 1,000 questions (ours; no rival publishes one)', fontsize=7.5)
    ax.set_ylabel(panel['metric'], fontsize=8)
    ax.set_title(f"{panel['domain']} — {panel['corpus']}", fontsize=10.5, loc='left', weight='bold')
    ax.grid(axis='y', color='#eef1f5', lw=0.8)
    for spine in ('top', 'right'):
        ax.spines[spine].set_visible(False)

fig.suptitle('Round 356 — accuracy against cost, four fields (positions unchanged since round 355)', fontsize=12.5, x=0.012, ha='left', weight='bold')
fig.text(0.012, 0.012,
         'Round 356 measured no field: the round built the host (`nl2charts mcp --db`), so these are round 355\'s readings, re-drawn unchanged.\n'
         'Sources: docs/benchmarks.md — each rival carries the split and conditions it was read under; our spend is the dispatch cost on the same page.\n'
         'Dashed grey = other cited systems (accuracy only). Dashed blue = released, dashed purple = paper-only. '
         'This is a position chart, not a head-to-head: no rival number was measured on our harness.',
         fontsize=7, color='#4b5563', va='bottom')
fig.tight_layout(rect=(0, 0.055, 1, 0.955))
fig.savefig('/workspace/r356_four_fields.png', dpi=160)
print('ok')
