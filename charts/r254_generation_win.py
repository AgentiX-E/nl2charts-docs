"""Round 254: the Text2Viz generation arm wins the pre-registered comparison.

Rounds 251-253 shipped the LIDA-style generation arm (model writes a plotting program, a sandboxed
worker runs it), then repaired the runner-only defects its first dispatches exposed: a `print()` in
generated code corrupting the worker's JSON stream, a capped failure list dropping rows from the
judge's scope, an allowlist that refused the in-memory helpers LIDA itself uses, a runner missing
pandas/numpy, and a decode coordinate that did not match the baselines.

Dispatch 46898860340 produced the first clean reading on the same zhipu/glm-4.6v default-decode
instrument and first-100 window as the LIDA and advisor baselines. The generation arm scores 8.10
conditioned on rendered (4.53 LIDA, 4.04 advisor, 1.82 rule) and 7.37 full-window with failed rows
counted zero (4.26 LIDA). Paired on the shared graded ids: diff +3.57 vs LIDA (t=6.05, McNemar 35:4,
p<0.001) and +3.11 full-window (t=5.51). All three pre-registered branches agree: `main-line`, not
a tie and not a negative. Cost CNY 0.3678 for 100 generated + graded rows. Per the pre-registered
rule the next step is a reverse ablation; this figure claims the mechanism result, not a leaderboard
number. Competitor numbers are fixed baselines, not re-runs.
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
    fig.suptitle('Text2SQL — accuracy vs cost (round 254: unchanged — project focus on Text2Viz; training-free mechanisms exhausted)',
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
    fig.suptitle('Text2Viz — accuracy vs cost (round 254: generation arm wins the pre-registered pair)',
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

    right.set_title('Text2Vis correctness — four arms, one ruler (glm-4.6v default decode)', color=INK, fontsize=9.5)
    names = ['generation arm\n(r254, MAIN-LINE)', 'LIDA\n(LLM generation)',
             'opt-in advisor\n(LLM selection)', 'rule-based\n(default, zero-LLM)']
    vals = [8.10, 4.53, 4.04, 1.82]
    colors = [OURS, TRAINED, OURS, CLOSED]
    y = np.arange(len(names))
    right.barh(y, vals, color=colors, height=0.6)
    right.set_yticks(y); right.set_yticklabels(names, fontsize=8.5); right.invert_yaxis()
    right.set_xlim(0, 10); right.set_xlabel('chart correctness (0–10, glm-4.6v judge)')
    for i, v in enumerate(vals):
        right.text(v + 0.12, i, f'{v:.2f}', va='center', fontsize=8.5, color=INK)
    # full-window (failed rows = 0) as a hollow marker on the generation bar
    right.scatter([7.37], [0], marker='D', s=80, facecolors='white', edgecolors=INK, lw=1.6, zorder=4)
    right.text(7.55, 0.32, '7.37 full-window', va='center', fontsize=7.6, color=MUTED)
    right.text(0.5, 0.99, 'gen − LIDA = +3.57 (t=6.05; McNemar 35:4, p<0.001) — pre-registered MAIN-LINE',
               ha='center', va='top', fontsize=7.8, color=OURS, transform=right.transAxes)
    right.grid(axis='x', color=GRID, lw=0.7); right.set_axisbelow(True)

    fig.text(0.5, 0.022,
             'r254 — Text2Viz: the generation arm (LIDA shape: model writes a plotting program, sandbox runs it) wins the r251-pre-registered pair. Dispatch 46898860340 on the same glm-4.6v / default-decode / first-100 ruler as the baselines: 100/100 generated (0 skips), 93 rendered, 91 graded. Conditioned on rendered generation 8.10 vs LIDA 4.53 (paired n=87, diff +3.57, t=6.05, McNemar 35:4 p<0.001) and advisor 4.04 (diff +3.98, t=6.76); full-window (failed rows = 0) 7.37 vs LIDA 4.26 (n=100, diff +3.11, t=5.51). All three pre-registered branches: MAIN-LINE (not within-MDE tie, not negative); next step is a reverse ablation removing one mechanism at a time. Cost CNY 0.3678/100 rows (text 0.14 + vision 0.23). This claims the mechanism result, not a leaderboard number. Text2SQL frozen (WikiSQL 85.3, Spider 61.9, BIRD mini 64.3/dev 65.93/R-VES 59.81); nvBench2 F1@3 32.23 and Text2Vis top-1 664/1470 frozen. Competitor numbers are baselines, not re-runs.',
             ha='center', va='bottom', fontsize=6.1, color=MUTED)
    fig.tight_layout(rect=[0, 0.08, 1, 0.94])
    fig.savefig(path, bbox_inches='tight', facecolor='#fbfbf8')
    plt.close(fig)


if __name__ == '__main__':
    text2sql('/workspace/docs-src/charts/r254_text2sql_two_axes.png')
    text2viz('/workspace/docs-src/charts/r254_text2viz_two_axes.png')
    print('wrote r254_text2sql_two_axes.png, r254_text2viz_two_axes.png')
