"""Round 258: the generation guard's file-IO ban was bypassable; a real bug, fixed at zero cost.

Round 257 closed the last training-free lever on paper (perfect repair ceiling +0.70 < MDE 2.0),
so a paid re-test is cost-blocked. This round audited the guard between untrusted LLM output and
exec in the render worker. staticAllowlist claimed file IO through io is blocked, but only matched
io.open(...); from io import open as f, FileIO, open_code, star imports, and getattr(io, 'open')
all passed with filesystem access. The fix checks from-import members and refuses reflection
primitives. No leaderboard number moves; competitor baselines are frozen, taken once, not re-run.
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
BUG = '#c0392b'
FIXED = '#27ae60'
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
    fig.suptitle('Text2SQL — accuracy vs cost (round 258: unchanged — guard fix is Text2Viz)',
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
    right.scatter(7.5, 63.64, s=110, marker='X', color=BUG, zorder=4, edgecolor='white', lw=1)
    right.annotate('deepseek-v4-pro (CLOSED)\n63.64% EX · ¥110 · -2.09pp, p=0.341',
                   (7.5, 63.64), textcoords='offset points', xytext=(-150, -34),
                   fontsize=7.5, color=BUG,
                   arrowprops=dict(arrowstyle='->', color=BUG, lw=0.8))
    right.set_xlabel('relative token cost (1× = nl2charts, log scale)')
    right.set_ylabel('dev EX (%)')
    right.set_xscale('log'); right.set_ylim(58, 84); right.set_xlim(0.6, 14)
    right.grid(color=GRID, lw=0.7); right.set_axisbelow(True)
    right.text(0.03, 0.97,
               'r258 — Text2SQL frozen:\n'
               '\u2022 full-loaded 9-candidate arm:\n'
               '  61.56%, -5.49pp vs OpenSearch\n'
               '  67.05% (lower bound).\n'
               '\u2022 strong linker arm: 58.96%,\n'
               '  narrower pool; negative.\n'
               '\u2022 residual is generation/\n'
               '  demonstrations/backbone.\n'
               '  CNY 130 sample proposal withdrawn.',
               fontsize=5.4, color=BUG, va='top', transform=right.transAxes,
               bbox=dict(boxstyle='round,pad=0.25', fc='#fdf2f0', ec=BUG, lw=0.6, alpha=0.95))

    fig.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(path, bbox_inches='tight', facecolor='#fbfbf8')
    plt.close(fig)


def text2viz(path):
    fig, (left, right) = plt.subplots(1, 2, figsize=(13.0, 5.6), dpi=170)
    fig.suptitle('Text2Viz — generation arm MAIN-LINE (r254); guard boundary fixed (r258)',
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

    right.set_title('Guard boundary — 8 confirmed bypasses, before vs after', color=INK, fontsize=9.5)
    # A status grid: each row is a bypass form, columns are before/after. Colour + word make the
    # state unambiguous (a zero-width bar would hide the "after" column entirely).
    labels = [
        'from io import open as f', 'from io import FileIO as F',
        'from io import open_code', 'from io import *',
        'getattr(io, "open")', 'setattr(io, ...)',
        'delattr(io, ...)', 'vars(io)',
    ]
    yy = np.arange(len(labels))
    right.set_yticks(yy); right.set_yticklabels(labels, fontsize=7.6); right.invert_yaxis()
    right.set_ylim(len(labels) - 0.4, -0.9)
    right.set_xlim(0, 2)
    right.set_xticks([0.5, 1.5]); right.set_xticklabels(['before fix', 'after fix'], fontsize=8.5)
    for y in yy:
        right.add_patch(plt.Rectangle((0.05, y - 0.32), 0.9, 0.64,
                                      facecolor=BUG, alpha=0.85, edgecolor='none'))
        right.add_patch(plt.Rectangle((1.05, y - 0.32), 0.9, 0.64,
                                      facecolor=FIXED, alpha=0.85, edgecolor='none'))
        right.text(0.5, y, 'ADMITTED', ha='center', va='center', fontsize=7.2,
                   color='white', fontweight='bold')
        right.text(1.5, y, 'REFUSED', ha='center', va='center', fontsize=7.2,
                   color='white', fontweight='bold')
    right.tick_params(axis='y', length=0)
    for spine in ['top', 'right', 'left', 'bottom']:
        right.spines[spine].set_visible(False)

    fig.text(0.5, 0.022,
             'r258 — real security bug in the guard between untrusted LLM output and exec: staticAllowlist matched only io.open(...), so aliased '
             'from-imports and reflection (getattr/setattr/delattr/vars) reached the filesystem. Fixed: from-import members checked against '
             'FORBIDDEN_IO_MEMBERS, star imports refused whole, reflection primitives refused — each with a named reason → skip row, not exception. '
             'In-memory io.StringIO helper and legitimate from-imports unchanged. 8 red-first tests failed before the fix; 59 pass after; 9-case probe '
             'confirms every bypass refused. Committed r254 artifact unchanged, readout reprints 8.10 / 7.37 — no dispatch, ¥0. generate.ts coverage '
             '97.06/97.06/100/96.55, 164/164 ledger files at target. Text2SQL frozen (WikiSQL 85.3, Spider 61.9, BIRD mini 64.3/dev 65.93/R-VES 59.81); '
             'Text2Viz frozen (nvBench2 F1@3 32.23, Text2Vis top-1 664/1470, VisCodeBench instrumented).',
             ha='center', va='bottom', fontsize=5.8, color=MUTED)
    fig.tight_layout(rect=[0, 0.09, 1, 0.94])
    fig.savefig(path, bbox_inches='tight', facecolor='#fbfbf8')
    plt.close(fig)


if __name__ == '__main__':
    text2sql('/workspace/docs-src/charts/r258_text2sql_two_axes.png')
    text2viz('/workspace/docs-src/charts/r258_text2viz_two_axes.png')
    print('wrote r258_text2sql_two_axes.png, r258_text2viz_two_axes.png')
