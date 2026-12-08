"""The instrument's first reading: what the released answers say about the engine.

Two panels, one point: the fix moved 31 questions out of "our guard refused" and into "the engine
cannot parse", and 20 more into agreement - without changing the corpus, the graph or the answer
key. A single before/after bar would hide which of the two happened.
"""
import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt

STAGES = ['before the three fixes', 'after the three fixes']
AGREED = [193, 213]
DISAGREED = [35, 24]
FAILED = [42, 33]
COLORS = {'agreed': '#2f6f4e', 'disagreed': '#b8860b', 'engine': '#8c2f39', 'guard': '#5b5b7a'}

fig, (left, right) = plt.subplots(1, 2, figsize=(11.5, 4.6), gridspec_kw={'width_ratios': [1.35, 1]})
x = range(len(STAGES))
bottom = [0, 0]
for values, label, color in ((AGREED, 'agreed with the released answer', COLORS['agreed']),
                             (DISAGREED, 'disagreed (ran, different bag)', COLORS['disagreed']),
                             (FAILED, 'failed', COLORS['engine'])):
    left.bar(x, values, bottom=bottom, label=label, color=color, width=0.55)
    for index, value in enumerate(values):
        left.text(index, bottom[index] + value / 2, str(value), ha='center', va='center',
                  color='white', fontsize=10, fontweight='bold')
    bottom = [a + b for a, b in zip(bottom, values)]
left.set_xticks(list(x), STAGES)
left.set_ylabel('questions (nba, 270)')
left.set_title('The same 270 questions, before and after three fixes', fontsize=11, loc='left')
left.legend(loc='upper center', bbox_to_anchor=(0.5, -0.12), ncol=1, frameon=False, fontsize=8.5)
left.set_ylim(0, 285)
for side in ('top', 'right'):
    left.spines[side].set_visible(False)

attribution = ['guard refused\n(ours)', 'engine parser\n(theirs)', 'temporal field\n(theirs)']
before = [31, 0, 2]
after = [0, 31, 2]
width = 0.36
right.bar([i - width / 2 for i in range(3)], before, width=width, label='before', color=COLORS['guard'])
right.bar([i + width / 2 for i in range(3)], after, width=width, label='after', color=COLORS['engine'])
right.set_xticks(range(3), attribution, fontsize=8.5)
right.set_title('Whose refusal is it?', fontsize=11, loc='left')
right.legend(frameon=False, fontsize=8.5)
right.set_ylim(0, 36)
for side in ('top', 'right'):
    right.spines[side].set_visible(False)

fig.suptitle('CypherBench fidelity on nba, zero model calls: 213/270 answers reproduce (78.9%)',
             fontsize=12, x=0.01, ha='left')
fig.tight_layout(rect=(0, 0.02, 1, 0.94))
fig.savefig('/workspace/docremote/charts/r313_fidelity.png', dpi=160)
print('wrote r313_fidelity.png')
