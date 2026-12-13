"""The round's reading, drawn: what the two arms did on two stores, and the trap the gold column closes."""
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

readings = {entry['arm']: entry for entry in json.load(open('/workspace/nl2charts/eval/baseline/graph-endpoint.json'))['readings']}
OUTCOMES = [('passed', '#2f9e44'), ('wrong', '#f08c00'), ('rejected', '#868e96'), ('unexecutable', '#c1121f')]

fig, (left, right) = plt.subplots(1, 2, figsize=(13.2, 5.0), gridspec_kw={'width_ratios': [1.5, 1]})
rows = []
for arm in ('rules', 'llm-link'):
    for store in ('memory', 'real'):
        counts = {name: sum(1 for case in readings[arm][store] if case['outcome'] == name) for name, _ in OUTCOMES}
        rows.append((f"{arm} · {'vendored store' if store == 'memory' else 'neo4j 5.26'}", counts))

for index, (label, counts) in enumerate(rows):
    start = 0
    for name, colour in OUTCOMES:
        value = counts[name]
        if value == 0:
            continue
        left.barh(index, value, left=start, color=colour, height=0.6, edgecolor='white', linewidth=0.8)
        if value >= 3:
            left.text(start + value / 2, index, str(value), ha='center', va='center', fontsize=8,
                      color='white', weight='bold')
        start += value
left.set_yticks(range(len(rows)), [label for label, _ in rows], fontsize=9)
left.invert_yaxis()
left.set_xlim(0, 20)
left.set_xticks([0, 5, 10, 15, 20])
left.set_xlabel('questions (20)', fontsize=8)
left.set_title('The same 20 questions, two arms, two stores\n'
               'rules: 0 of 20 passed · llm-link: 20 of 20 — on both', fontsize=10.5, loc='left', weight='bold')
handles = [plt.Rectangle((0, 0), 1, 1, color=colour) for _, colour in OUTCOMES]
left.legend(handles, [name for name, _ in OUTCOMES], frameon=False, fontsize=8, ncol=4,
            loc='upper center', bbox_to_anchor=(0.5, -0.22))
for spine in ('top', 'right'):
    left.spines[spine].set_visible(False)

bars = [('gold column\n(same rows?)', 2, '#c1121f'), ('verdict column\n(same outcome?)', 10, '#f08c00')]
right.barh([0, 1], [value for _, value, _ in bars], color=[colour for *_, colour in bars], height=0.46)
for index, (label, value, _) in enumerate(bars):
    right.text(value + 0.5, index, f'{value} of 20 identical', va='center', fontsize=9.5, weight='bold')
right.set_yticks([0, 1], [label for label, _, _ in bars], fontsize=9)
right.set_xlim(0, 22)
right.set_xticks([0, 5, 10, 15, 20])
right.invert_yaxis()
right.set_xlabel('cases that agreed, on a store that answers nothing\n'
                 'the verdict column credits it with ten passes it never earned', fontsize=8)
right.set_title('A dead store agrees with itself\nthe gold column closes that hole',
                fontsize=10.5, loc='left', weight='bold')
for spine in ('top', 'right'):
    right.spines[spine].set_visible(False)

fig.suptitle('Round 355 — graph-endpoint, run 49126953255 (20 calls, ≈¥0.13)', fontsize=11.5, x=0.012, ha='left', weight='bold')
fig.text(0.012, 0.015, 'Left: eval/baseline/graph-endpoint.json (both arms, one answer each, executed on both stores). '
         'Right: test/graph-endpoint.test.ts against a store that returns no rows — gold and answer are both empty, and '
         'rows compare equal.', fontsize=7, color='#4b5563')
fig.tight_layout(rect=(0, 0.10, 1, 0.92))
fig.savefig('/workspace/r355_endpoint.png', dpi=160)
print('ok')
