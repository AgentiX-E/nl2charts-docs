"""Round 256: the reverse ablation is paid, and the three prompt mechanisms price below MDE.

Round 255 could price only the guard offline (0 refusals) and reported the three prompt mechanisms'
reach (93/100), with correctness deltas honestly marked "requires dispatch". Round 256 first fixed
the wiring bug that would have re-bought the full prompt three times, then dispatched three genuine
single-mechanism variants at the same coordinate (zhipu glm-4.6v default decode, first 100, same rows,
same grader) and paired each against the committed r254 full arm.

The measured deltas (full minus variant, paired on shared ids and again on the full window) are all
below the instrument's 2.0-point MDE: goal -0.41 (p=0.42), data +1.13 (McNemar p=0.041, significant
but sub-MDE), scaffold -0.36 (p=0.51). The data mechanism's raw means (8.10 vs 6.95) look like a win
but collapse to +1.13 once paired on shared rows -- a composition artifact of which rows drew. The
minimum mechanism set is empty: keep the full prompt as the validated safe default, and do not claim
that any single prompt lever carries the generation arm's win.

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
    fig.suptitle('Text2SQL — accuracy vs cost (round 256: unchanged — focus on Text2Viz ablation)',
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
               'r256 — Text2SQL frozen:\n'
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
    fig.suptitle('Text2Viz — generation arm wins (r254), reverse ablation paid & priced (r256)',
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

    right.set_title('Measured Δ = full − variant (both denominators)', color=INK, fontsize=9.5)
    # full minus ablated variant, paired on shared ids (conditioned) and on the full window.
    mech = ['goal', 'data', 'scaffold']
    cond = [-0.41, 1.13, -0.36]
    fullw = [-0.25, 0.56, 0.42]
    pval = ['p=0.42', 'p=0.041*', 'p=0.51']
    x = np.arange(len(mech)); w = 0.34
    right.bar(x - w/2, cond, w, color=PENDING, label='conditioned (shared ids)')
    right.bar(x + w/2, fullw, w, color=GATE, alpha=0.75, label='full-window (failed = 0)')
    right.axhline(0, color=INK, lw=0.8)
    right.axhline(2.0, color=OURS, ls='--', lw=1.0)
    right.text(2.48, 2.06, 'MDE 2.0', fontsize=7.4, color=OURS, va='bottom')
    right.set_xticks(x); right.set_xticklabels(mech, fontsize=9)
    right.set_xlim(-0.6, 2.6); right.set_ylim(-0.8, 2.6)
    right.set_ylabel('Δ correctness (0–10)')
    for i in range(len(mech)):
        right.text(i - w/2, cond[i] + (0.08 if cond[i] >= 0 else -0.18),
                   f'{cond[i]:+.2f}', ha='center', fontsize=7.6, color=INK)
        right.text(i + w/2, fullw[i] + (0.08 if fullw[i] >= 0 else -0.18),
                   f'{fullw[i]:+.2f}', ha='center', fontsize=7.6, color=GATE)
        right.text(i, -0.72, pval[i], ha='center', fontsize=7.0, color=MUTED)
    right.legend(fontsize=7.2, loc='upper left', frameon=False)
    right.text(0.5, 0.99, 'data is significant (p=0.041) but Δ 1.13 < MDE → droppable, not a claim',
               ha='center', va='top', fontsize=7.2, color=GATE, transform=right.transAxes)
    right.grid(axis='y', color=GRID, lw=0.7); right.set_axisbelow(True)

    fig.text(0.5, 0.022,
             'r256 — three single-mechanism variants dispatched at the r254 coordinate (zhipu glm-4.6v default decode, first 100, same rows/grader); '
             '¥1.06 total (gen ¥0.40 + judge ¥0.67), competitors not re-run. A wiring bug found by the rule-14 audit would have re-bought the full '
             'prompt three times as a fake zero delta; fixed by moving buildAblatedPrompt into the runner leaf (one source of truth). Rule-14 check: '
             'no-data raw means 8.10 vs 6.95 look like a win, but pairing on shared rows collapses it to +1.13 — a composition artifact. All three '
             'deltas sit below the 2.0-point MDE on both denominators; minimum mechanism set = (none necessary), so keep the full prompt as the safe '
             'default. 25 red-first tests at 100/100/100/100, wired into gate:all. Text2SQL frozen (WikiSQL 85.3, Spider 61.9, BIRD mini 64.3/dev '
             '65.93/R-VES 59.81); Text2Viz frozen (nvBench2 F1@3 32.23, Text2Vis top-1 664/1470, VisCodeBench instrumented).',
             ha='center', va='bottom', fontsize=5.9, color=MUTED)
    fig.tight_layout(rect=[0, 0.09, 1, 0.94])
    fig.savefig(path, bbox_inches='tight', facecolor='#fbfbf8')
    plt.close(fig)


if __name__ == '__main__':
    text2sql('/workspace/docs-src/charts/r256_text2sql_two_axes.png')
    text2viz('/workspace/docs-src/charts/r256_text2viz_two_axes.png')
    print('wrote r256_text2sql_two_axes.png, r256_text2viz_two_axes.png')
