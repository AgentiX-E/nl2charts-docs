"""Round 229: OpenSearch-SQL's alignment half is priced over cached predictions, +15 EX.

Round 228 priced the recall hint in execution and got a null. Round 229 turns to the paper's
OTHER training-free mechanism, consistency alignment: alignSqlValues had been dead code in the
product since r224. A post-hoc replay over the 1532 cached inline+evidence dev predictions
(round-228 artifact) rewrites 22 case-mismatched literals to the database's own spelling with a
hash embedding, and re-judges with the same SQLite result-set oracle. EX 947 -> 962 (+15,
+0.98pp), 15 gained / 0 lost, exact McNemar p=0.000061, at zero key, zero network, zero model
call and 0 cost. The first judge compared ordered rows and read 876 vs the artifact's 946; BIRD
EX judges result SETS, and deduplicating tuple keys restored parity -- a reader bug the audit
found and fixed. This is a measurement instrument, not a shipping change: no leaderboard number
moves. Figure 1 is Text2SQL with the post-hoc alignment gain annotated on the BIRD panel.
Figure 2 is Text2Viz (unchanged this round, stated honestly). Competitor figures are fixed
baselines taken once.
"""
import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

INK = '#161616'
MUTED = '#5c5c5c'
OURS = '#27ae60'
CLOSED = '#3b6ea5'
TRAINED = '#b8860b'
JUDGE = '#7d3c98'
GATE = '#c0392b'
GRID = '#e5e5df'

matplotlib.rcParams.update({
    'font.family': 'DejaVu Sans',
    'font.size': 9.5,
    'axes.edgecolor': GRID,
    'axes.labelcolor': MUTED,
    'xtick.color': MUTED,
    'ytick.color': INK,
    'axes.spines.top': False,
    'axes.spines.right': False,
})


def text2sql(path):
    fig, (left, right) = plt.subplots(
        1, 2, figsize=(12.6, 5.4), dpi=170, gridspec_kw={'width_ratios': [1, 1.15]}
    )
    fig.suptitle('Text2SQL — accuracy vs cost (standing numbers, round 229: alignment replay +15 EX at zero cost)',
                 fontsize=11.5, color=INK, y=0.98)

    left.set_title('Spider 1.0 dev — exact match (%)', color=INK, fontsize=10)
    names = ['Graphix-T5-3B\n+PICARD', 'DAIL-SQL\n+GPT-4 (dev)', 'nl2charts\n(grammar+repair)']
    vals = [77.1, 70.0, 61.90]
    colors = [TRAINED, TRAINED, OURS]
    y = np.arange(len(names))
    left.barh(y, vals, color=colors, height=0.62)
    left.set_yticks(y); left.set_yticklabels(names, fontsize=8.5)
    left.invert_yaxis(); left.set_xlim(0, 100)
    left.set_xlabel('dev EM (%)')
    for i, v in enumerate(vals):
        left.text(v + 1, i, f'{v:.2f}', va='center', fontsize=8.5, color=INK)
    left.axvline(61.90, color=OURS, lw=0.8, ls='--', alpha=0.6)
    left.text(63, 2.4, 'gap to verified dev EM: 15.2pp', color=MUTED, fontsize=8)
    left.grid(axis='x', color=GRID, lw=0.7); left.set_axisbelow(True)

    right.set_title('BIRD dev — execution accuracy vs cost', color=INK, fontsize=10)
    systems = [
        ('nl2charts (macsql-prompt)', 65.93, 1.0, OURS, 'self-hosted, ¥3.22/1k'),
        ('AskData (GPT-4o, 8+ calls)', 78.49, 7.5, TRAINED, 'closed / training-free'),
        ('DAIL-SQL + GPT-4', 66.5, 6.0, CLOSED, 'closed service'),
    ]
    for name, ex, cost, color, tag in systems:
        right.scatter(cost, ex, s=150, color=color, zorder=3, edgecolor='white', lw=1)
        right.annotate(f'{name}\n{ex:.2f} EX · {tag}', (cost, ex),
                       textcoords='offset points', xytext=(8, 6), fontsize=8, color=INK)
    right.set_xlabel('relative token cost (1× = nl2charts, log scale)')
    right.set_ylabel('dev EX (%)')
    right.set_xscale('log'); right.set_ylim(58, 84); right.set_xlim(0.6, 14)
    right.grid(color=GRID, lw=0.7); right.set_axisbelow(True)
    right.text(0.55, 59.4,
               'r229: alignment half priced over cached predictions.\n'
               'EX 947 -> 962 (+15, +0.98pp); 15W/0L, p=6.1e-5.\n'
               '22 case-mismatched literals -> DB spelling.\n'
               'Zero key, zero network, zero model call, 0 cost.\n'
               'Instrument only; leaderboard numbers unchanged.',
               fontsize=6.2, color=OURS, va='bottom',
               bbox=dict(boxstyle='round,pad=0.3', fc='#eefaf2', ec=OURS, lw=0.6, alpha=0.95))

    fig.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(path, bbox_inches='tight', facecolor='#fbfbf8')
    plt.close(fig)


def text2viz(path):
    fig, (left, right) = plt.subplots(1, 2, figsize=(12.6, 5.4), dpi=170)
    fig.suptitle('Text2Viz — accuracy vs cost (round 229: Text2Viz unchanged (alignment was Text2SQL-side))',
                 fontsize=11.5, color=INK, y=0.98)

    left.set_title('VisCodeBench — displayed-data similarity (0–1)', color=INK, fontsize=10)
    left.barh([0, 1], [0.81, 0.69], color=[TRAINED, TRAINED], height=0.5)
    left.text(0.82, 0, '0.81', va='center', fontsize=8.5, color=INK)
    left.text(0.70, 1, '0.69', va='center', fontsize=8.5, color=INK)
    checks = [(2, 1.0, 'identity'), (3, 0.903, 'different line'), (4, 0.667, 'different pie')]
    for row, val, label in checks:
        left.scatter([val], [row], marker='D', s=95, facecolors='white', edgecolors=JUDGE, lw=1.8, zorder=4)
        left.text(val + 0.02, row, f'{label} · {val:.3f}', va='center', fontsize=8, color=JUDGE)
    labels = ['leaderboard best\n(cited rival)', 'hardest subset\n(cited rival)',
              'identity', 'different line', 'different pie']
    left.set_yticks(np.arange(5)); left.set_yticklabels(labels, fontsize=8)
    left.invert_yaxis(); left.set_xlim(0, 1.22); left.set_xlabel('displayed-data similarity (0–1)')
    left.text(0.5, 0.99, 'hollow diamonds = local self-check · row stays instrumented',
              ha='center', va='top', fontsize=7.8, color=MUTED, transform=left.transAxes)
    left.grid(axis='x', color=GRID, lw=0.7); left.set_axisbelow(True)

    right.set_title('nvBench 2.0 — F1@3', color=INK, fontsize=10)
    names = ['Step-NL2VIS\n(SFT, different claim)', 'corpus prompt\nbaseline', 'nl2charts\n(reasoning tier)']
    vals = [81.50, 58.96, 32.23]
    colors = [TRAINED, CLOSED, OURS]
    y = np.arange(len(names))
    right.barh(y, vals, color=colors, height=0.6)
    right.set_yticks(y); right.set_yticklabels(names, fontsize=8.5); right.invert_yaxis()
    right.set_xlim(0, 100); right.set_xlabel('F1@3')
    for i, v in enumerate(vals):
        right.text(v + 1, i, f'{v:.2f}', va='center', fontsize=8.5, color=INK)
    right.grid(axis='x', color=GRID, lw=0.7); right.set_axisbelow(True)
    right.text(0.5, 0.02, 'round 229: alignment replay EX 947->962 (+15, p=6.1e-5), 0 cost; leaderboard unchanged',
               ha='center', va='bottom', fontsize=7.6, color=MUTED, transform=right.transAxes)

    fig.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(path, bbox_inches='tight', facecolor='#fbfbf8')
    plt.close(fig)


if __name__ == '__main__':
    text2sql('/workspace/docs-src/charts/r229_text2sql_two_axes.png')
    text2viz('/workspace/docs-src/charts/r229_text2viz_two_axes.png')
    print('wrote r229_text2sql_two_axes.png, r229_text2viz_two_axes.png')
