"""Round 241: localize the 4.90pp same-model gap as already-priced, and fix a false-perfect report.

The user challenged the recurring "strong model" excuse. Re-reading the repository's own evidence:
1. MAC-SQL beats us 67.89% vs 62.99% EX on BIRD dev in the SAME harness, SAME deepseek-chat,
   SAME two-hour window (benchmarks.md section 4184) -- so the gap is pipeline, not model.
2. But every mechanism the gap was attributed to is already priced and closed:
   - 1.81pp selection sits inside the run's 5.42pp resolution (section 3936);
   - the largest generation bucket, a missing condition (I-45, 28/48 wins gross), was registered
     and closed as negative: 2 of 61 cases, 0.13pp (technical design sections 80, 16926);
   - the value lever was priced twice (samples +1.24pp, oracle ceiling +2.82pp);
   - the refiner's -4.22pp was a retracted small-sample artifact; its full-split +14.40pp fires
     only on the 7% of failed executions and is already shipped as macsql-prompt+repair.
3. So no paid "reproduce X" arm is proposed -- it would re-measure a closed mechanism. The
   remaining 12.56pp to a GPT-4o 8+ call system is generation-side and a cost/backbone decision.

The round also fixed a real reporting BUG in eval/bird/condition-gate.ts: worstFold seeded its
reduction at 1, so a gate that never fired printed "worst db 100.0%" beside "precision 0.0%".
It now returns 0 when no fold fired. Two red-first tests pin it; gate:all green; zero LLM, zero
dispatch, CNY 0. Figure 1 is Text2SQL with the localization annotated on the BIRD panel.
Figure 2 is Text2Viz (unchanged, stated honestly). Competitor figures are fixed baselines.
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
    fig.suptitle('Text2SQL — accuracy vs cost (round 243: standings unchanged; pre-dispatch alignment guard added so an exclude_dbs cut can never again score 498-vs-346; the 8.67pp same-model OpenSearch-SQL gap is decomposed arithmetically to generation/retrieval)',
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
    right.text(0.03, 0.97,
               'r243 - no leaderboard move:\n'
               '\u2022 NEW pre-dispatch guard:\n'
               '  ours hash == coordinates hash,\n'
               '  refuse 498-vs-346 in seconds.\n'
               '\u2022 8.67pp gap decomposed:\n'
               '  50 rival-only vs 20 ours-only,\n'
               '  net 30 = delta; only differing\n'
               '  coordinate is generation/\n'
               '  retrieval (model/judge held).\n'
               '\u2022 26 at the 6h cap remain\n'
               '  a lower bound, unattributed.',
               fontsize=5.5, color=GATE, va='top', transform=right.transAxes,
               bbox=dict(boxstyle='round,pad=0.25', fc='#fdf2f0', ec=GATE, lw=0.6, alpha=0.95))

    fig.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(path, bbox_inches='tight', facecolor='#fbfbf8')
    plt.close(fig)


def text2viz(path):
    fig, (left, right) = plt.subplots(1, 2, figsize=(12.6, 5.4), dpi=170)
    fig.suptitle('Text2Viz — accuracy vs cost (round 243: standings unchanged — NEW opt-in judge render mode lets the same judge score the product advisor form with cached choices and zero model calls; default rule still 1.72 vs LIDA 4.53 on 94 rows)',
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


    fig.text(0.5, 0.022,
             'r243 (standings unchanged): NEW opt-in judge render mode -- cached LLM choices decide the mark, zero model calls, same 94 rows / same glm-4.6v judge, so the product advisor form can finally be measured; '
             'default rule still 1.72/6.35 vs LIDA 4.53/8.05; opt-in advisor top-1 58.57% chat / 59.52% reasoner vs rule 45.17%; '
             'NEW Text2SQL pre-dispatch alignment guard; 8.67pp same-model gap decomposed to generation/retrieval. No paid run, no leaderboard move.',
             ha='center', va='bottom', fontsize=6.1, color=MUTED)
    fig.tight_layout(rect=[0, 0.08, 1, 0.94])
    fig.savefig(path, bbox_inches='tight', facecolor='#fbfbf8')
    plt.close(fig)


if __name__ == '__main__':
    text2sql('/workspace/docs-src/charts/r243_text2sql_two_axes.png')
    text2viz('/workspace/docs-src/charts/r243_text2viz_two_axes.png')
    print('wrote r243_text2sql_two_axes.png, r243_text2viz_two_axes.png')
