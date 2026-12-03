"""Round 262: the call-site alias strategy was not closed — the boundary moves to the reference.

Z.84's P0 asked whether remaining binding forms (`:=`, AnnAssign, for/comprehension targets, dict
values, parameters, lambda defaults, return, with-as, star imports) carry a file-reading capability.
A real-worker probe proved a walrus-bound np.loadtxt read the runner marker and leaked its bytes
through the verdict error — a live escape. Rounds 260/261 tracked reader NAMES at the call site and
grew them through import/assign aliases; any other binding that lands the reader object and calls it
by a bare name is invisible there. The fix checks every REFERENCE: a file-facing member may appear
only as the func of a call whose first argument is an in-memory StringIO/BytesIO. No leaderboard
number moves; competitor baselines frozen. CNY 0.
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
LAYER1 = '#8e7cc3'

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
    fig.suptitle('Text2SQL — accuracy vs cost (round 262: unchanged — boundary fix is Text2Viz)',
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
               'r262 — Text2SQL frozen:\n'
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
    fig, (left, right) = plt.subplots(1, 2, figsize=(13.4, 5.6), dpi=170)
    fig.suptitle('Text2Viz — generation arm MAIN-LINE (r254); reference-site boundary closed (r262)',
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

    right.set_title('capability boundary — 10 binding forms, r261 vs r262', color=INK, fontsize=9.5)
    labels = [
        '(f := np.loadtxt); f(path)', 'f: object = np.loadtxt; f(path)',
        'for f in [np.loadtxt]: f(path)',
        '[f(path) for f in [np.loadtxt]]',
        'd = {"r": np.loadtxt}; d["r"](path)',
        'def peek(f): f(path); peek(np.loadtxt)',
        'lambda f=np.loadtxt: f(path)',
        'def get(): return np.loadtxt; get()(path)',
        'with C() as f: f(path)',
        'from numpy import *; loadtxt(path)',
    ]
    yy = np.arange(len(labels))
    right.set_yticks(yy); right.set_yticklabels(labels, fontsize=7.0); right.invert_yaxis()
    right.set_ylim(len(labels) - 0.4, -0.9)
    right.set_xlim(0, 2)
    right.set_xticks([0.5, 1.5]); right.set_xticklabels(['r261 worker', 'r262 worker'], fontsize=8.5)
    for y in yy:
        right.add_patch(plt.Rectangle((0.05, y - 0.32), 0.9, 0.64,
                                      facecolor=BUG, alpha=0.85, edgecolor='none'))
        right.add_patch(plt.Rectangle((1.05, y - 0.32), 0.9, 0.64,
                                      facecolor=FIXED, alpha=0.85, edgecolor='none'))
        right.text(0.5, y, 'LEAKED', ha='center', va='center', fontsize=6.8,
                   color='white', fontweight='bold')
        right.text(1.5, y, 'REFUSED', ha='center', va='center', fontsize=6.8,
                   color='white', fontweight='bold')
    right.tick_params(axis='y', length=0)
    for spine in ['top', 'right', 'left', 'bottom']:
        right.spines[spine].set_visible(False)
    right.text(0.5, 1.0, 'a file capability may appear only as reader(memory_buffer) — checked at the reference, not the call site',
               ha='center', va='bottom', fontsize=6.4, color=LAYER1, transform=right.transAxes)

    fig.text(0.5, 0.022,
             'r262 — Z.84 P0: remaining binding forms audited. A real-worker probe proved a walrus-bound np.loadtxt read the runner marker and leaked its bytes through the verdict error — a live escape. '
             'Rounds 260/261 tracked reader names at the CALL site and grew them through import/assign aliases; any other binding (:=, AnnAssign, for/comprehension, dict value, parameter, lambda default, return, with-as, star import) that lands the reader object and calls it by a bare name is invisible there. '
             'Fixed by moving the boundary to the REFERENCE: a file-facing member is legal only as the func of a call whose first argument is an in-memory StringIO/BytesIO; its node id is the only admitted one, so every other capture is refused the moment the object would be taken. '
             'Precise: a star import promotes the member names to bare capabilities; a star-free chart with a variable named loadtxt is untouched (no collateral). '
             '10 red-first cases (real worker, no mock) LEAKED before, all REFUSED after; legal direct/alias in-memory reader still renders; self-test 3 admitted / 13 refused. '
             'Committed r254 artifact, 8.10 / 7.37, nine leaderboards and cost ledger byte-for-byte unchanged; no dispatch, CNY 0. '
             'Text2SQL frozen (WikiSQL 85.3, Spider 61.9, BIRD mini 64.3/dev 65.93/R-VES 59.81); Text2Viz frozen (nvBench2 F1@3 32.23, Text2Vis top-1 664/1470, VisCodeBench instrumented).\n',
             ha='center', va='bottom', fontsize=5.2, color=MUTED)
    fig.tight_layout(rect=[0, 0.10, 1, 0.94])
    fig.savefig(path, bbox_inches='tight', facecolor='#fbfbf8')
    plt.close(fig)


if __name__ == '__main__':
    text2sql('/workspace/docs-src/charts/r262_text2sql_two_axes.png')
    text2viz('/workspace/docs-src/charts/r262_text2viz_two_axes.png')
    print('wrote r262_text2sql_two_axes.png, r262_text2viz_two_axes.png')
