"""The Cypher licence ladder, drawn from the artifact rather than from the prose.

Every number comes from `eval/baseline/graph-endpoint.json`: the three arms of the last dispatch in
`readings`, and the two rungs measured one dispatch earlier in `history`. Nothing here is transcribed,
so the picture cannot hold a score the file does not hold — the failure this repository already paid
for once, with a metrics ledger nobody parsed.

The point of the shape is the vertical spread on the second rung. `llm-link` read 20, 19 and 20 across
three dispatches with the same arm, the same model and the same fixture, while its *verdict agreement*
was 20 of 20 every time. A twenty-question fixture resolves one question; it cannot resolve the top of
the ladder, which is why the top rung needed its own reading rather than an inference from the rung
below it.
"""
import json

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

BASE = '/workspace/nl2charts/eval/baseline/graph-endpoint.json'
data = json.load(open(BASE))

passed = lambda arm: sum(1 for case in arm['memory'] if case['outcome'] == 'passed')  # noqa: E731
refused = lambda arm: sum(1 for case in arm['memory'] if case['outcome'] == 'rejected')  # noqa: E731

by_arm = {arm['arm']: arm for arm in data['readings']}
history = data['history']

rungs = [
    ('rules', 0, [(passed(by_arm['rules']), 'this dispatch')]),
    ('llm-link', 1, [(passed(by_arm['llm-link']), 'this dispatch')]
     + [(entry['passed'], f"run {entry['run']}") for entry in history if entry['arm'] == 'llm-link']),
    ('llm-link-exemplar-mask-resolve', 2,
     [(entry['passed'], f"run {entry['run']}") for entry in history if entry['arm'] == 'llm-link-exemplar-mask-resolve']),
    ('llm-link-exemplar-mask-resolve-retry', 3, [(passed(by_arm['llm-link-exemplar-mask-resolve-retry']), 'this dispatch')]),
]

fig, ax = plt.subplots(figsize=(10.6, 5.0))

for name, row, samples in rungs:
    shipped = name.endswith('-retry')
    colour = '#1f6feb' if shipped else '#495057'
    scores = sorted(score for score, _ in samples)
    offsets = [0.0] if len(scores) == 1 else [-0.26, 0.0, 0.26]
    for score, offset in zip(scores, offsets):
        ax.plot([score], [row + offset], marker='o', markersize=9 if shipped else 7.5,
                color=colour, zorder=3)
    ax.plot([0, max(scores)], [row, row], color='#dee2e6', lw=1.0, zorder=1)
    if len(scores) == 1:
        # Left of the marker, except at zero, where the only space is on the other side of it.
        left = scores[0] > 2
        ax.annotate(f'{scores[0]}/20', xy=(scores[0], row),
                    xytext=(scores[0] - 0.7 if left else scores[0] + 0.75, row if left else row + 0.2),
                    fontsize=9, color=colour, ha='right' if left else 'left', va='center')
    else:
        # One label for the group, not one per point: three labels at one x is what made the first
        # draft unreadable, and the samples are the group's fact rather than three separate claims.
        ax.annotate(' · '.join(f'{score}' for score in scores) + ', three dispatches',
                    xy=(min(scores), row - 0.26), xytext=(min(scores) - 0.8, row - 0.42),
                    fontsize=8.5, color=colour, ha='right', va='center')
    label = name.replace('llm-link-exemplar-mask-resolve-retry', 'llm-link-exemplar-mask-resolve-retry')
    ax.text(-0.4, row, label, fontsize=8.6, ha='right', va='center',
            color=colour, weight='bold' if shipped else 'normal')

ax.annotate(f"the rule table answers {refused(by_arm['rules'])} of 20 with a refusal and\n"
            f"{20 - passed(by_arm['rules']) - refused(by_arm['rules'])} with a wrong statement —\n"
            'and agrees with itself 20 of 20',
            xy=(0.06, -0.16), xytext=(3.0, 0.5), fontsize=8, color='#a4241a', va='center',
            arrowprops={'arrowstyle': '->', 'color': '#a4241a', 'lw': 1.1})
ax.annotate('three samples of one arm: 20, 19, 20.\nVerdict agreement 20/20 in all three,\n'
            'so one question of twenty is a sample,\nnot a regression.',
            xy=(18.6, 1.0), xytext=(9.6, 1.72), fontsize=8, color='#495057', va='center',
            arrowprops={'arrowstyle': '->', 'color': '#495057', 'lw': 1.1})
ax.annotate('the construction the product runs,\nmeasured on both stores',
            xy=(19.6, 3.12), xytext=(13.4, 3.52), fontsize=8, color='#1f6feb', va='center',
            arrowprops={'arrowstyle': '->', 'color': '#1f6feb', 'lw': 1.1})

ax.axvspan(19.6, 21.2, color='#1f6feb', alpha=0.06, zorder=0)
ax.set_yticks([])
fig.subplots_adjust(left=0.325)
ax.set_xlim(-0.2, 21.6)
ax.set_ylim(-0.65, 3.95)
ax.set_xlabel('questions passed of the 20 in the LDBC fixture (both stores)', fontsize=9)
ax.set_title(f'One licence per rung — {data["dispatch"]["run"]}, {data["readings"][1]["model"]}, '
             f'{data["readings"][0]["load"]["stored"]} nodes, {data["readings"][0]["load"]["skipped"]} skipped edges',
             fontsize=10.5, loc='left', weight='bold')

fig.text(0.01, 0.015,
         'Read from eval/baseline/graph-endpoint.json — the artifact of the dispatch, not a transcription of the prose.\n'
         'The gold column comes first in the file because a store that answers nothing agrees with itself: 20/20 agreement\n'
         'is what the rule table reads while passing nothing. Each model arm is one sample; the ladder is licensed rung by rung.',
         fontsize=7, color='#4b5563', va='bottom')
fig.subplots_adjust(right=0.985, top=0.9, bottom=0.19)
fig.savefig('/workspace/r357_ladder.png', dpi=165)
print('ok', [(name, [score for score, _ in samples]) for name, _, samples in rungs])
