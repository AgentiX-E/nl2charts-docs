"""One vocabulary fix, 270 questions.

The first paid reading of CypherBench's nba graph came back 6/270. The queries were not malformed;
they were unfalsifiable: the schema reader had left `name` out of the vocabulary and declared the
loader's key `id` as the identifier, so every constant was matched against a UUID. After the fix the
same corpus, graph and arm answer 174/270.

Two panels: what the 270 questions produced before and after, and the same 270 split by outcome so
the 151 empty results are visible rather than summarised away.
"""
import json
import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt

BEFORE = json.load(open('/tmp/art/real-nba.json'))
AFTER = json.load(open('/tmp/art4/real-nba.json'))

ORDER = ['passed', 'failed', 'rejected', 'unexecutable']
LABEL = {'passed': 'answered correctly', 'failed': 'ran, different answer',
         'rejected': 'refused (empty result / unsupported)', 'unexecutable': 'statement did not run'}
COLOR = {'passed': '#2f6f4e', 'failed': '#b8860b', 'rejected': '#8c2f39', 'unexecutable': '#5b5b7a'}


def counts(reading):
    out = {k: 0 for k in ORDER}
    for detail in reading['details']:
        out[detail['outcome']] += 1
    return out


before, after = counts(BEFORE), counts(AFTER)
total = len(BEFORE['details'])

fig, (left, right) = plt.subplots(1, 2, figsize=(11.6, 4.7), gridspec_kw={'width_ratios': [1, 1.25]})

stages = ['before the fix\n6/270 = 2.2%', 'after the fix\n178/270 = 65.9%']
bottom = [0, 0]
for outcome in ORDER:
    values = [before[outcome], after[outcome]]
    left.bar(range(2), values, bottom=bottom, width=0.55, color=COLOR[outcome], label=LABEL[outcome])
    for index, value in enumerate(values):
        if value >= 12:
            left.text(index, bottom[index] + value / 2, str(value), ha='center', va='center',
                      color='white', fontsize=10, fontweight='bold')
    bottom = [a + b for a, b in zip(bottom, values)]
left.set_xticks(range(2), stages, fontsize=9)
left.set_ylabel('questions (nba, 270)')
left.set_title('Same corpus, same graph, same arm', fontsize=11, loc='left')
left.set_ylim(0, 285)
left.legend(loc='upper center', bbox_to_anchor=(0.5, -0.2), ncol=2, frameon=False, fontsize=8)
for side in ('top', 'right'):
    left.spines[side].set_visible(False)

# Where the 151 empty results went: the refused column is the one the fix moved.
labels = ['answered\ncorrectly', 'ran, different\nanswer', 'refused\n(empty / unsupported)', 'did not\nrun']
keys = ORDER
width = 0.36
lefts = [i - width / 2 for i in range(4)]
rights = [i + width / 2 for i in range(4)]
right.bar(lefts, [before[k] for k in keys], width=width, color='#9a9a9a', label='before')
right.bar(rights, [after[k] for k in keys], width=width, color='#2f6f4e', label='after')
for index, k in enumerate(keys):
    right.text(lefts[index], before[k] + 4, str(before[k]), ha='center', fontsize=9, color='#444444')
    right.text(rights[index], after[k] + 4, str(after[k]), ha='center', fontsize=9, color='#2f6f4e')
right.set_xticks(range(4), labels, fontsize=9)
right.set_title('The 152 refusals were the vocabulary, not the model', fontsize=11, loc='left')
right.legend(frameon=False, fontsize=9)
right.set_ylim(0, 205)
for side in ('top', 'right'):
    right.spines[side].set_visible(False)

fig.suptitle('CypherBench nba, deepseek-chat, arm llm-link: one schema fix moves 172 of 270 questions',
             fontsize=12, x=0.01, ha='left')
fig.tight_layout(rect=(0, 0.06, 1, 0.93))
fig.savefig('/workspace/docremote/charts/r314_vocabulary.png', dpi=160)
print('before', before, 'after', after, 'total', total)
