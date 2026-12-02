"""Round 246: an authorized experiment turned out to be already closed — and negatively.

Round 245 ended by asking the user to authorize a "backbone upgrade" controlled experiment as
the next paid step toward SOTA. The user authorized it. Round 246 read the repository's own
benchmark ledger before dispatching and found the experiment had already been run twice:

  * S1-b (42250903916): deepseek-v4-pro, 5.6x the width, +3.13pp at p=0.0004 on a 58.2% arm.
  * 45090651019: the same wide base on the shipped prompt macsql-bird-os, -2.09pp
    (63.64% vs 66.58%), p=0.341, for CNY 110.08 (39x the shipped route).

  The pre-registered adoption bar was >= +2.30pp with p<0.05; the frontier reading cannot clear it.
  The base-model route is closed. Dispatching the authorized experiment would have re-bought a
  negative result the repository already held — exactly what standing rule 15 forbids.

So instead of spending, this round built the root-cause fix: a machine-readable registry of eight
closed levers, each with its evidence run and closing reason, and a gate that refuses a closed
lever by name before a model call is bought. 12 red-first tests plus a self-test pin it, including
a real alias-shadowing bug the tests found. gate:all is green (8,340 tests; eval 158/158; coverage
99.61/98.4/100/99.61). Both figures are the standing accuracy-vs-cost picture, annotated with the
closed-backbone finding. Competitor numbers are fixed baselines, not re-runs.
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
    fig.suptitle('Text2SQL — accuracy vs cost (round 246: the authorized backbone experiment was already closed — wide base -2.09pp at the frontier, p=0.341, CNY 110; no new spend, standings unchanged)',
                 fontsize=11, color=INK, y=0.98)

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
    # The closed backbone experiment, shown as the negative reading it actually was.
    right.scatter(7.5, 63.64, s=110, marker='X', color=GATE, zorder=4, edgecolor='white', lw=1)
    right.annotate('deepseek-v4-pro (CLOSED)\n63.64% EX · ¥110 · -2.09pp, p=0.341',
                   (7.5, 63.64), textcoords='offset points', xytext=(-150, -34),
                   fontsize=7.5, color=GATE,
                   arrowprops=dict(arrowstyle='->', color=GATE, lw=0.8))
    right.set_xlabel('relative token cost (1× = nl2charts, log scale)')
    right.set_ylabel('dev EX (%)')
    right.set_xscale('log'); right.set_ylim(58, 84); right.set_xlim(0.6, 14)
    right.grid(color=GRID, lw=0.7); right.set_axisbelow(True)
    right.text(0.03, 0.97,
               'r246 — authorized experiment was\n'
               'already closed (rule 15):\n'
               '\u2022 wide base on shipped prompt:\n'
               '  -2.09pp, p=0.341, 39x cost.\n'
               '\u2022 8 closed levers now in a\n'
               '  machine-readable registry;\n'
               '  gate refuses re-spend by name.\n'
               '\u2022 root-cause fix, CNY 0;\n'
               '  8,340 tests green.',
               fontsize=5.5, color=GATE, va='top', transform=right.transAxes,
               bbox=dict(boxstyle='round,pad=0.25', fc='#fdf2f0', ec=GATE, lw=0.6, alpha=0.95))

    fig.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(path, bbox_inches='tight', facecolor='#fbfbf8')
    plt.close(fig)


def text2viz(path):
    fig, (left, right) = plt.subplots(1, 2, figsize=(12.6, 5.4), dpi=170)
    fig.suptitle('Text2Viz — accuracy vs cost (round 246: standings unchanged — the opt-in advisor LIDA-parity lever is registered closed; no new paid reading this round)',
                 fontsize=11, color=INK, y=0.98)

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

    right.set_title('Text2Vis correctness — three arms, one ruler', color=INK, fontsize=10)
    names = ['LIDA\n(LLM generation)', 'opt-in advisor\n(LLM selection)', 'rule-based\n(default, zero-LLM)']
    vals = [4.53, 4.04, 1.82]
    colors = [TRAINED, OURS, CLOSED]
    y = np.arange(len(names))
    right.barh(y, vals, color=colors, height=0.6)
    right.set_yticks(y); right.set_yticklabels(names, fontsize=8.5); right.invert_yaxis()
    right.set_xlim(0, 6); right.set_xlabel('chart correctness (0–10, glm-4.6v judge)')
    for i, v in enumerate(vals):
        right.text(v + 0.08, i, f'{v:.2f}', va='center', fontsize=8.5, color=INK)
    right.text(0.5, 0.99, 'advisor − LIDA = −0.47 (t=−0.76, p=0.62, n.s.) — registered closed',
               ha='center', va='top', fontsize=8, color=OURS, transform=right.transAxes)
    right.grid(axis='x', color=GRID, lw=0.7); right.set_axisbelow(True)

    fig.text(0.5, 0.022,
             'r246 (standings unchanged): the r244 paid reading still stands — advisor 4.04/10, rule 1.82, LIDA 4.53 (all glm-4.6v, think=default, first-100); advisor-LIDA -0.47 (t=-0.76, p=0.62, NOT significant). This round spends CNY 0 and re-runs no competitor: it registers the closed levers so a future round cannot re-buy a negative result. nvBench2 F1@3 32.23 and Text2Vis top-1 664/1470 are frozen.',
             ha='center', va='bottom', fontsize=6.1, color=MUTED)
    fig.tight_layout(rect=[0, 0.08, 1, 0.94])
    fig.savefig(path, bbox_inches='tight', facecolor='#fbfbf8')
    plt.close(fig)


if __name__ == '__main__':
    text2sql('/workspace/docs-src/charts/r246_text2sql_two_axes.png')
    text2viz('/workspace/docs-src/charts/r246_text2viz_two_axes.png')
    print('wrote r246_text2sql_two_axes.png, r246_text2viz_two_axes.png')
