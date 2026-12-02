"""Round 245: a system-level audit of a project at engineering steady state.

After 244 rounds the repository is green on every gate: 8,295 tests pass, four-dimension
coverage is 99.61/98.4/100/99.61 with 158/158 eval files at target, zero v8-ignore
annotations, zero TODO/FIXME, zero credential-shaped strings, zero open PRs and both
dispatch-time guards wired into their workflows. Rounds 238-244 established, with real
same-model runs, that every named OpenSearch-SQL mechanism is already ported or priced,
that the residual 8.67pp Text2SQL gap is a generation-side / backbone-cost decision, and
that the product's opt-in advisor reaches LIDA parity at correctness level (p=0.62).

This round spends no money and moves no leaderboard number. It integrates those
conclusions into both repositories and reports the standing ten questions against the
authoritative baselines. Both figures are the accuracy-vs-cost standing, annotated with
the steady-state audit result. Competitor figures are fixed baselines, not re-runs.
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
    fig.suptitle('Text2SQL — accuracy vs cost (round 245: steady-state audit, standings unchanged; no paid experiment this round — the 8.67pp OpenSearch-SQL gap stays a priced generation/retrieval baseline)',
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
               'r245 steady-state audit:\n'
               '\u2022 8,295 tests green;\n'
               '  coverage 99.61/98.4/100/99.61,\n'
               '  158/158 eval files at target.\n'
               '\u2022 0 TODO, 0 v8-ignore,\n'
               '  0 secrets, 0 open PRs.\n'
               '\u2022 5 OpenSearch mechanisms\n'
               '  all ported or priced;\n'
               '  8.67pp gap = generation/\n'
               '  retrieval + backbone cost.\n'
               '\u2022 no new paid run (rule 15);\n'
               '  competitor numbers unchanged.',
               fontsize=5.5, color=GATE, va='top', transform=right.transAxes,
               bbox=dict(boxstyle='round,pad=0.25', fc='#fdf2f0', ec=GATE, lw=0.6, alpha=0.95))

    fig.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(path, bbox_inches='tight', facecolor='#fbfbf8')
    plt.close(fig)


def text2viz(path):
    fig, (left, right) = plt.subplots(1, 2, figsize=(12.6, 5.4), dpi=170)
    fig.suptitle('Text2Viz — accuracy vs cost (round 245: steady-state audit — opt-in advisor holds LIDA parity at correctness level, 4.04 vs 4.53 with p=0.62; standings unchanged)',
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
    right.text(0.5, 0.99, 'advisor − LIDA = −0.47 (t=−0.76, p=0.62, n.s.)',
               ha='center', va='top', fontsize=8, color=OURS, transform=right.transAxes)
    right.grid(axis='x', color=GRID, lw=0.7); right.set_axisbelow(True)

    fig.text(0.5, 0.022,
             'r245 (standings unchanged): the paid reading from r244 still stands — advisor 4.04/10 correctness, rule 1.82, LIDA 4.53 (all glm-4.6v, think=default, first-100). advisor-rule +2.22 (t=5.28, good-chart McNemar p=3e-6); advisor-LIDA -0.47 (t=-0.76, p=0.62, NOT significant). This round spends CNY 0 and re-runs no competitor; it audits the steady state and integrates the conclusions into both repositories. nvBench2 F1@3 32.23 and Text2Vis top-1 664/1470 are frozen.',
             ha='center', va='bottom', fontsize=6.1, color=MUTED)
    fig.tight_layout(rect=[0, 0.08, 1, 0.94])
    fig.savefig(path, bbox_inches='tight', facecolor='#fbfbf8')
    plt.close(fig)


if __name__ == '__main__':
    text2sql('/workspace/docs-src/charts/r245_text2sql_two_axes.png')
    text2viz('/workspace/docs-src/charts/r245_text2viz_two_axes.png')
    print('wrote r245_text2sql_two_axes.png, r245_text2viz_two_axes.png')
