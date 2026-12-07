"""Round 292: three prompt defects, one pruning measurement, and the order they were found in.

The left panel is the reading as it stands: four arms on the same twenty SPARQL questions, cost
against agreement. The right panel is the same corpus read three times, in the order the defects
were repaired — a prompt that could not say "film", a statement gate that read a SPARQL predicate
list as two statements, and a prompt that never said what a predicate connects. The right panel
exists because the middle row is the one that looks like pruning failing, and it was not pruning:
it was a range the prompt could not state, and the full-schema arm was failing on it too.
"""
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# arm → (passed, total, yuan) for the reading as it stands
ARMS = [
    ("rules", 1, 20, 0.0),
    ("rules-llm", 14, 20, 0.040),
    ("llm (full schema)", 20, 20, 0.062),
    ("llm-pruned", 20, 20, 0.025),
]

# The three dispatches, as they actually read. The first row is before the semicolon fix, the
# second is after it, the third adds the predicate range.
RUNS = {
    "rules": [1, 1, 1],
    "rules-llm": [11, 13, 14],
    "llm (full)": [16, 19, 20],
    "llm-pruned": [15, 16, 20],
}
LABELS = ["582a524c\nclasses", "4c559eab\n+ semicolon gate", "d16bef2e\n+ predicate range"]

fig, (left, right) = plt.subplots(1, 2, figsize=(13.8, 5.4), gridspec_kw={"width_ratios": [1, 1.3]})

# Two arms tie at 100%, so each annotation is pushed away from the other rather than sat on top.
OFFSETS = {"llm (full schema)": (10, 6), "llm-pruned": (10, -34), "rules-llm": (10, 6), "rules": (10, 6)}
for name, passed, total, cost in ARMS:
    x = max(cost, 2e-4)
    y = 100 * passed / total
    left.scatter(x, y, s=110, zorder=3)
    left.annotate(f"{name}\n{passed}/{total} · ¥{cost:.3f}", (x, y), textcoords="offset points",
                  xytext=OFFSETS[name], fontsize=9)
left.set_xscale("log")
left.set_xlim(8e-5, 0.5)
left.set_ylim(0, 118)
left.set_xlabel("cost per run, yuan (log scale)")
left.set_ylabel("execution agreement, %")
left.set_title("Text2Sparql · 20 questions · self-contained fixture")
left.grid(alpha=0.25)

width = 0.2
for index, (name, series) in enumerate(RUNS.items()):
    xs = [i + (index - 1.5) * width for i in range(len(series))]
    right.bar(xs, [100 * value / 20 for value in series], width=width, label=name)
    for x, value in zip(xs, series):
        right.text(x, 100 * value / 20 + 1.5, str(value), ha="center", fontsize=8)
right.set_xticks(range(len(LABELS)))
right.set_xticklabels(LABELS, fontsize=8)
right.set_ylim(0, 108)
right.set_ylabel("execution agreement, %")
right.set_title("the same corpus read three times, as each defect was repaired")
right.legend(fontsize=8, frameon=False, ncol=2)
right.grid(axis="y", alpha=0.25)

fig.tight_layout()
fig.savefig("/workspace/docs-src/readings/292/r292_sparql_prompt.png", dpi=170)

json.dump(
    {
        "suite": "sparql",
        "questions": 20,
        "arms": [{"arm": a, "passed": p, "total": t, "yuan": c} for a, p, t, c in ARMS],
        "runs": RUNS,
        "commits": ["582a524c", "4c559eab", "d16bef2e"],
        "tokens": {
            "582a524c": {"llm": [20472, 900], "llm-pruned": [6213, 988]},
            "4c559eab": {"llm": [25592, 1182], "llm-pruned": [6787, 1178]},
            "d16bef2e": {"llm": [26532, 1177], "llm-pruned": [7727, 1175]},
        },
        "note": "Row 2 is the one that looks like pruning failing; the three questions it lost were a range no prompt stated. Row 3 proves it: both arms 20/20.",
    },
    open("/workspace/docs-src/readings/292/r292_sparql_prompt.json", "w"),
    indent=2,
)
print("wrote readings/292/r292_sparql_prompt.png")
