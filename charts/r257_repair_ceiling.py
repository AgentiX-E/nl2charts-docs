"""Round 257: execution-feedback self-repair is priced, and its ceiling sits below MDE.

Round 256 closed the prompt-mechanism ablation with an empty minimum set. The source literature
(arXiv:2506.06175 Draft->Execute->Repair; VisCoder/VisCoder2 self-debug; VisPath feedback
aggregation; LIDA vizrepairer.py) names the one remaining training-free lever: feed the seven
render failures' errors back to the model and rewrite the program. Unlike repair.ts (which re-asks
a mark choice), this rewrites code from the error raised -- rule 16 authorises it.

The decisive reading is an offline bound, not a paid dispatch. From the committed r254 artifact
(7 failures / 100 scored, 91 judged, conditioned mean 8.10), even a perfect repair of all seven
rows into 10/10 charts adds at most +0.70 full-window and +0.1357 conditioned -- both far below
the instrument's 2.0-point MDE. No dispatch can produce a decision-grade reading, so the lever is
closed on paper (verdict below-mde). The mechanism is implemented and ready should the window
grow past 20 failures, where the bound crosses MDE.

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
    fig.suptitle('Text2SQL — accuracy vs cost (round 257: unchanged — focus on Text2Viz repair ceiling)',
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
               'r257 — Text2SQL frozen:\n'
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
    fig.suptitle('Text2Viz — generation arm MAIN-LINE (r254); reverse ablation (r256); repair ceiling (r257)',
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

    right.set_title('Perfect-repair ceiling vs MDE — no dispatch bought', color=INK, fontsize=9.5)
    # Best case: all 7 failed rows become perfect 10/10 charts. Two denominators.
    labels = ['full-window\n7×10/100', 'conditioned\n7×(10−8.10)/98']
    ceiling = [0.70, 0.1357]
    x = np.arange(len(labels)); w = 0.5
    bars = right.bar(x, ceiling, w, color=PENDING, edgecolor=MUTED, lw=0.8)
    right.axhline(2.0, color=GATE, ls='--', lw=1.2)
    right.text(1.5, 2.05, 'MDE 2.0 (instrument resolution)', fontsize=8, color=GATE, va='bottom', ha='center')
    right.set_xticks(x); right.set_xticklabels(labels, fontsize=8.6)
    right.set_ylim(0, 2.7); right.set_ylabel('best possible gain (correctness pts)')
    for i, v in enumerate(ceiling):
        right.text(i, v + 0.06, f'+{v:.2f}', ha='center', fontsize=9, color=INK)
        right.annotate('', xy=(i, v), xytext=(i, 2.0),
                       arrowprops=dict(arrowstyle='<->', color=MUTED, lw=0.7, ls=':'))
    right.text(0.5, 0.95, 'Even a PERFECT repair is below MDE on both denominators → verdict below-mde, requiresDispatch=false',
               ha='center', va='top', fontsize=7.0, color=GATE, transform=right.transAxes)
    right.grid(axis='y', color=GRID, lw=0.7); right.set_axisbelow(True)

    fig.text(0.5, 0.022,
             'r257 — training-free lever read from source (arXiv:2506.06175 Draft→Execute→Repair; VisCoder/VisCoder2; VisPath; LIDA vizrepairer.py): '
             'feed the 7 model-code-bug failures back and rewrite the program (distinct from the closed repair.ts mark-choice lever). '
             'Implemented as a pure module: second-turn prompt with failed code + exact error, shared allowlist classifier, provider-injected arm, '
             'and an offline perfect-repair ceiling. Bound from committed r254 artifact: full-window +0.70, conditioned +0.1357 — both below the '
             '2.0-point MDE, so no paid dispatch can be decision-grade; lever closed on paper (flips to dispatch-justified past 20 failures). '
             '46 red-first tests, new file 100/100/100/97.22, 164/164 ledger files at target, bench:text2vis:repair-readout wired into gate:all. '
             '¥0 spent, no dispatch, competitors not re-run. Text2SQL frozen (WikiSQL 85.3, Spider 61.9, BIRD mini 64.3/dev 65.93/R-VES 59.81); '
             'Text2Viz frozen (nvBench2 F1@3 32.23, Text2Vis top-1 664/1470, VisCodeBench instrumented).',
             ha='center', va='bottom', fontsize=5.9, color=MUTED)
    fig.tight_layout(rect=[0, 0.09, 1, 0.94])
    fig.savefig(path, bbox_inches='tight', facecolor='#fbfbf8')
    plt.close(fig)


if __name__ == '__main__':
    text2sql('/workspace/docs-src/charts/r257_text2sql_two_axes.png')
    text2viz('/workspace/docs-src/charts/r257_text2viz_two_axes.png')
    print('wrote r257_text2sql_two_axes.png, r257_text2viz_two_axes.png')
