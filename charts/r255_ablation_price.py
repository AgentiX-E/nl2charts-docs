"""Round 255: the generation-arm reverse ablation, priced from the answer already bought.

r254 won the pre-registered Text2Viz pair (+3.57pp over LIDA) and its verdict scheduled a reverse
ablation: remove one mechanism at a time and read the delta as *action amount*, not a raw score,
because one lever (0.5-1pp) sits below this instrument's 2.0-point MDE. This figure reports what the
committed r254 artifact already prices, with no new dispatch and no leaderboard movement.

The rule-14 audit of the runner artifact found the generation arm refused no program at all
(verdictKinds {code:100, skip:0}), so the static guard's correctness action is exactly zero; the 7
render failures were model code bugs (shape mismatch, a hallucinated presidents_names.csv, three
column KeyErrors), not allowlist refusals. The three prompt-layer mechanisms (goal, data, scaffold)
were present on every one of the 93 rendered figures, so their reach is 93/100 and their correctness
deltas are honestly marked "requires dispatch" -- the bought answer contains no row without them.

Competitor numbers are fixed baselines, taken once and not re-run.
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
PENDING = '#9b8aa0'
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
    fig.suptitle('Text2SQL — accuracy vs cost (round 255: unchanged — focus on Text2Viz ablation)',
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
               'r255 — Text2SQL frozen:\n'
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
    fig, (left, right) = plt.subplots(1, 2, figsize=(12.9, 5.6), dpi=170)
    fig.suptitle('Text2Viz — generation arm wins (r254), reverse ablation priced offline (r255)',
                 fontsize=11, color=INK, y=0.98)

    left.set_title('Four arms, one ruler (glm-4.6v default decode)', color=INK, fontsize=9.5)
    names = ['generation arm\n(r254, MAIN-LINE)', 'LIDA\n(LLM generation)',
             'opt-in advisor\n(LLM selection)', 'rule-based\n(default, zero-LLM)']
    vals = [8.10, 4.53, 4.04, 1.82]
    colors = [OURS, TRAINED, OURS, CLOSED]
    y = np.arange(len(names))
    left.barh(y, vals, color=colors, height=0.6)
    left.set_yticks(y); left.set_yticklabels(names, fontsize=8.5); left.invert_yaxis()
    left.set_xlim(0, 10); left.set_xlabel('chart correctness (0–10)')
    for i, v in enumerate(vals):
        left.text(v + 0.12, i, f'{v:.2f}', va='center', fontsize=8.5, color=INK)
    left.scatter([7.37], [0], marker='D', s=80, facecolors='white', edgecolors=INK, lw=1.6, zorder=4)
    left.text(7.55, 0.32, '7.37 full-window', va='center', fontsize=7.6, color=MUTED)
    left.text(0.5, 0.99, 'gen − LIDA = +3.57 (t=6.05; McNemar 35:4, p<0.001) — pre-registered MAIN-LINE',
              ha='center', va='top', fontsize=7.6, color=OURS, transform=left.transAxes)
    left.grid(axis='x', color=GRID, lw=0.7); left.set_axisbelow(True)

    right.set_title('Reverse ablation — action amount from the bought answer', color=INK, fontsize=9.5)
    mech = ['guard\n(static allowlist)', 'goal\n(plan-first)', 'data\n(verbatim CSV)', 'scaffold\n(full program)']
    reach = [0, 93, 93, 93]
    bars = right.barh(np.arange(4), reach, color=[GATE, PENDING, PENDING, PENDING], height=0.55)
    right.set_yticks(np.arange(4)); right.set_yticklabels(mech, fontsize=8.5); right.invert_yaxis()
    right.set_xlim(0, 108); right.set_xlabel('rows touched / 100 scored')
    right.text(1.5, 0, '0 refusals → correctness action 0.00', va='center', fontsize=8, color=GATE)
    for i in (1, 2, 3):
        right.text(95, i, '93 reach', va='center', fontsize=8, color=INK)
        right.text(95, i + 0.32, 'Δ requires dispatch', va='center', fontsize=7.4, color=PENDING)
    right.text(0.5, 0.99,
               'Δ read as action amount, not score (one lever 0.5–1pp < 2.0pp MDE)',
               ha='center', va='top', fontsize=7.4, color=MUTED, transform=right.transAxes)
    right.grid(axis='x', color=GRID, lw=0.7); right.set_axisbelow(True)

    fig.text(0.5, 0.022,
             'r255 — reverse ablation priced from the committed r254 artifact (no new dispatch, ¥0, no leaderboard movement). '
             'Rule-14 audit of run 46898860340: generation refused 0 of 100 programs (verdictKinds code=100/skip=0), so the guard\'s '
             'correctness action is 0.00; the 7 render failures were model code bugs (shape mismatch, a hallucinated presidents_names.csv, '
             'three column KeyErrors), not allowlist refusals — its safety value stays qualitative and is never scored. The three prompt-layer '
             'mechanisms (goal/data/scaffold) were present on all 93 rendered figures, so their reach is 93/100 and their correctness deltas '
             'are honestly "requires dispatch". ablatePrompt applies byte-exact single-mechanism removals; 31 red-first tests at '
             '100/100/100/100, wired into gate:all. Text2SQL frozen (WikiSQL 85.3, Spider 61.9, BIRD mini 64.3/dev 65.93/R-VES 59.81); '
             'Text2Viz frozen (nvBench2 F1@3 32.23, Text2Vis top-1 664/1470, VisCodeBench instrumented). Competitor numbers are baselines, not re-runs.',
             ha='center', va='bottom', fontsize=6.0, color=MUTED)
    fig.tight_layout(rect=[0, 0.09, 1, 0.94])
    fig.savefig(path, bbox_inches='tight', facecolor='#fbfbf8')
    plt.close(fig)


if __name__ == '__main__':
    text2sql('/workspace/docs-src/charts/r255_text2sql_two_axes.png')
    text2viz('/workspace/docs-src/charts/r255_text2viz_two_axes.png')
    print('wrote r255_text2sql_two_axes.png, r255_text2viz_two_axes.png')
