"""Round 251: the Text2Viz generation arm, closed by a misapplied rule and now shipped.

The user ended the Text2SQL parity debate (the CNY 130 large-sample proposal was withdrawn: it only
measured the size of the gap, it did not move a leaderboard) and redirected the project to Text2Viz.

The opt-in advisor (mark selection) already matches LIDA at correctness level (p=0.62), so the only
unpriced mechanism on the path to Step-NL2VIS, and the one standing instruction 16 names, is the
generation arm: let a model write the plotting program and run it. LIDA's VizGenerator/ChartExecutor
was read at pin d892e20. Round 234 had refused it under a "zero LLM" gate — a Text2SQL cost rule
misapplied to a Text2Viz path rule 16 explicitly opens. This round TDD-shipped it behind a static
allowlist (safer than LIDA's bare exec) and fixed two wiring bugs found on the way: a skip booked as
a refusal would make every generated artifact ungradable (the judge aligns on rendered+failed), and
the CLI entry top-level calls omitted argv, so the first dispatch died before generating any token.

Both figures are the standing accuracy-vs-cost picture, annotated with this finding. The generation
arm is shown as dispatched-pending; no SOTA claim is made until the paired readout returns. The
competitor numbers are fixed baselines, not re-runs. First dispatch cost CNY 0 (failed pre-token).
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
PENDING = '#9b8aa0'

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
    fig.suptitle('Text2SQL — accuracy vs cost (round 251: unchanged — project focus moved to Text2Viz; training-free mechanisms exhausted)',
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
               'r251 — Text2SQL frozen:\n'
               '\u2022 full-loaded 9-candidate arm:\n'
               '  61.56%, -5.49pp vs OpenSearch\n'
               '  67.05% (lower bound).\n'
               '\u2022 strong linker arm: 58.96%,\n'
               '  narrower pool; negative.\n'
               '\u2022 residual is generation/\n'
               '  demonstrations/backbone.\n'
               '  CNY 130 sample proposal withdrawn.',
               fontsize=5.4, color=GATE, va='top', transform=right.transAxes,
               bbox=dict(boxstyle='round,pad=0.25', fc='#fdf2f0', ec=GATE, lw=0.6, alpha=0.95))

    fig.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(path, bbox_inches='tight', facecolor='#fbfbf8')
    plt.close(fig)


def text2viz(path):
    fig, (left, right) = plt.subplots(1, 2, figsize=(12.6, 5.4), dpi=170)
    fig.suptitle('Text2Viz — accuracy vs cost (round 251: generation arm shipped; paired readout dispatched-pending)',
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

    right.set_title('Text2Vis correctness — three arms + generation, one ruler', color=INK, fontsize=10)
    names = ['LIDA\n(LLM generation)', 'opt-in advisor\n(LLM selection)',
             'rule-based\n(default, zero-LLM)', 'generation arm\n(dispatched-pending)']
    vals = [4.53, 4.04, 1.82, None]
    colors = [TRAINED, OURS, CLOSED, PENDING]
    y = np.arange(len(names))
    drawn = [(i, v, c) for i, (v, c) in enumerate(zip(vals, colors)) if v is not None]
    right.barh([i for i, _, _ in drawn], [v for _, v, _ in drawn],
               color=[c for _, _, c in drawn], height=0.6)
    right.set_yticks(y); right.set_yticklabels(names, fontsize=8.5); right.invert_yaxis()
    right.set_xlim(0, 6); right.set_xlabel('chart correctness (0–10, glm-4.6v judge)')
    for i, v, _ in drawn:
        right.text(v + 0.08, i, f'{v:.2f}', va='center', fontsize=8.5, color=INK)
    right.scatter([0], [3], marker='o', s=90, facecolors='white', edgecolors=PENDING, lw=1.8, zorder=4)
    right.text(0.18, 3, 'awaiting paired readout (46881833494)', va='center', fontsize=7.8, color=PENDING)
    right.text(0.5, 0.99, 'advisor − LIDA = −0.47 (t=−0.76, p=0.62, n.s.) — registered LIDA-parity',
               ha='center', va='top', fontsize=8, color=OURS, transform=right.transAxes)
    right.grid(axis='x', color=GRID, lw=0.7); right.set_axisbelow(True)

    fig.text(0.5, 0.022,
             'r251 — Text2Viz: the generation arm (LIDA shape: model writes a plotting program, sandbox runs it) was TDD-shipped behind a static allowlist, safer than LIDA bare exec. Two wiring bugs fixed: skip must be a failed job (judge aligns on rendered+failed, not refusals), and the CLI top-level calls must pass argv (first dispatch died pre-token, CNY 0). Paired dispatch 46881833494 is pending on the same glm-4.6v / decode-off / first-100 ruler as LIDA 4.53 and advisor 4.04; pre-registered verdict: significant win -> new mainline + reverse ablation; within MDE -> parity; significant loss -> closed lever. No SOTA claim. Text2SQL frozen (WikiSQL 85.3, Spider 61.9, BIRD mini 64.3/dev 65.93/R-VES 59.81); nvBench2 F1@3 32.23 and Text2Vis top-1 664/1470 frozen. Competitor numbers are baselines, not re-runs.',
             ha='center', va='bottom', fontsize=6.1, color=MUTED)
    fig.tight_layout(rect=[0, 0.08, 1, 0.94])
    fig.savefig(path, bbox_inches='tight', facecolor='#fbfbf8')
    plt.close(fig)


if __name__ == '__main__':
    text2sql('/workspace/docs-src/charts/r251_text2sql_two_axes.png')
    text2viz('/workspace/docs-src/charts/r251_text2viz_two_axes.png')
    print('wrote r251_text2sql_two_axes.png, r251_text2viz_two_axes.png')
