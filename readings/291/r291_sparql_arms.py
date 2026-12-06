"""The round-291 Text2Sparql reading: three arms, and the two repairs that changed what the number meant.

The left panel is the reading as it now stands — execution agreement against cost on the same
twenty questions, one point per arm. The right panel is the same corpus read three times, in the
order the defects were found: a prompt carrying predicates and no individuals, the same prompt with
individuals, and finally a comparison that resolves an individual by what it names rather than by how
it is spelled. The right panel exists because the first number was not a measurement of the pipeline
and the third one is only partly one: a reader who sees 19/20 without seeing the two rows underneath
has been told the model improved by sixteen questions when what improved was, twice, the question.
"""
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# arm → (passed, total, yuan) for the reading as it stands
ARMS = [
    ("rules", 1, 20, 0.0),
    ("rules-llm", 13, 20, 0.038),
    ("llm", 19, 20, 0.058),
]

# arm → pass counts across the three dispatches, in the order the defects were fixed
PROGRESSION = {
    "rules": [1, 1, 1],
    "rules-llm": [4, 10, 13],
    "llm": [3, 14, 19],
}
STAGES = [
    "prompt: predicates only",
    "prompt: predicates\nand individuals",
    "compared by\nidentity",
]

fig, (left, right) = plt.subplots(1, 2, figsize=(13.6, 5.2), gridspec_kw={"width_ratios": [1, 1.25]})

for name, passed, total, cost in ARMS:
    x = max(cost, 2e-4)
    y = 100 * passed / total
    left.scatter(x, y, s=110, zorder=3)
    left.annotate(f"{name}\n{passed}/{total} · ¥{cost:.4f}", (x, y), textcoords="offset points",
                  xytext=(9, -4), fontsize=9)
left.set_xscale("log")
left.set_xlim(8e-5, 0.6)
left.set_ylim(0, 100)
left.set_xlabel("cost per run, yuan (log scale)")
left.set_ylabel("execution agreement, %")
left.set_title("Text2Sparql · 20 questions · self-contained fixture")
left.grid(alpha=0.25)

width = 0.26
for index, (name, series) in enumerate(PROGRESSION.items()):
    xs = [i + (index - 1) * width for i in range(len(STAGES))]
    right.bar(xs, [100 * value / 20 for value in series], width=width, label=name)
    for x, value in zip(xs, series):
        right.text(x, 100 * value / 20 + 1.5, str(value), ha="center", fontsize=9)
right.set_xticks(range(len(STAGES)))
right.set_xticklabels(STAGES, fontsize=9)
right.set_ylim(0, 105)
right.set_ylabel("execution agreement, %")
right.set_title("the same corpus read three times, as each defect was found")
right.legend(fontsize=9, frameon=False)
right.grid(axis="y", alpha=0.25)

fig.tight_layout()
fig.savefig("/workspace/docs-src/readings/291/r291_sparql_arms.png", dpi=170)

json.dump(
    {
        "suite": "sparql",
        "questions": 20,
        "arms": [{"arm": a, "passed": p, "total": t, "yuan": c} for a, p, t, c in ARMS],
        "progression": PROGRESSION,
        "stages": ["predicates only", "predicates and individuals", "compared by identity"],
        "runs": {"first": 47700916206, "second": 47702636966, "third": 47703839655},
        "note": "The third row repairs the instrument's comparison, not the pipeline; see 进度追踪报告 2.313 §4.",
    },
    open("/workspace/docs-src/readings/291/r291_sparql_arms.json", "w"),
    indent=2,
)
print("wrote readings/291/r291_sparql_arms.png")
