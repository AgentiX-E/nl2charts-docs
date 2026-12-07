"""Round 293: the ruler that credited a constant, and the spelling that bought nothing.

Left panel: the reading as it stands — four arms on twenty LDBC-shaped Cypher questions, execution
agreement against yuan per run. The rules arm sits on the floor at 0/20, which is where it always
was once a yes/no case stopped accepting any non-empty table as a "yes".

Right panel: three samples per model arm. It exists because the arm comparison is one question
apart and this endpoint is not deterministic, so the spread is the thing that decides whether a
difference is a difference. The two 16/17 clusters overlap, and the pattern arm's 14 is a sample
the DDL arm never produced — but its 17 is a sample the DDL arm only reached twice, so the honest
reading is "indistinguishable", not "worse by one".
"""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# arm → (pass per sample, yuan per sample)
ARMS = [
    ("rules", [0], 0.0),
    ("rules-llm", [7, 7, 7], 0.01984),
    ("llm (ddl)", [17, 17, 16], 0.03966),
    ("llm-pattern", [14, 16, 17], 0.03893),
]
TOTAL = 20

fig, (left, right) = plt.subplots(1, 2, figsize=(13.6, 5.4), gridspec_kw={"width_ratios": [1, 1.15]})

# Both model arms sit at the same height for one sample, so each annotation is pushed away from
# the other rather than sat on top.
OFFSETS = {
    "rules": (10, 6),
    "rules-llm": (10, 6),
    "llm (ddl)": (10, 10),
    "llm-pattern": (10, -30),
}
for name, samples, cost in ARMS:
    mean = sum(samples) / len(samples)
    x = max(cost, 2e-4)
    left.scatter(x, 100 * mean / TOTAL, s=110, zorder=3)
    left.annotate(
        f"{name}\n{mean:.2f}/{TOTAL} · ¥{cost:.4f}",
        (x, 100 * mean / TOTAL),
        textcoords="offset points",
        xytext=OFFSETS[name],
        fontsize=9,
    )
left.set_xscale("log")
left.set_xlim(8e-5, 0.5)
left.set_ylim(-4, 112)
left.set_xlabel("cost per run, yuan (log scale)")
left.set_ylabel("execution agreement, %")
left.set_title("Text2Cypher · 20 questions · self-contained LDBC fixture")
left.grid(alpha=0.25)

markers = {2: "o", 1: "D"}
for index, (name, samples, _cost) in enumerate(ARMS):
    xs = [index + (step - (len(samples) - 1) / 2) * 0.16 for step in range(len(samples))]
    right.scatter(xs, samples, s=90, marker=markers.get(len(samples), "o"), zorder=3)
    mean = sum(samples) / len(samples)
    right.plot([index - 0.32, index + 0.32], [mean, mean], linewidth=2, color="black")
    right.annotate(f"{mean:.2f}", (index + 0.34, mean), fontsize=9, va="center")
right.set_xticks(range(len(ARMS)))
right.set_xticklabels([f"{name}\n{len(samples)} sample" + ("s" if len(samples) > 1 else "") for name, samples, _ in ARMS], fontsize=9)
right.set_ylim(0, TOTAL + 2)
right.set_ylabel(f"passed of {TOTAL}")
right.set_title("every sample, because one sample cannot see its own noise")
right.grid(axis="y", alpha=0.25)

fig.tight_layout()
fig.savefig("/workspace/docs-src/readings/293/r293_cypher_arms.png", dpi=170)

json.dump(
    {
        "suite": "cypher",
        "questions": TOTAL,
        "run": "47729916808",
        "commit": "aedb96a6",
        "arms": [
            {
                "arm": name,
                "samples": samples,
                "mean": round(sum(samples) / len(samples), 3),
                "low": min(samples),
                "high": max(samples),
                "yuan_per_sample": cost,
            }
            for name, samples, cost in ARMS
        ],
        "misses": {
            "llm (ddl)": [
                "exact-long-comments-alfredo (reversed commentHasCreator, empty result)",
                "bool-justine-safari-post (reversed postHasCreator, false against a true gold)",
                "hop-johansson-knows-tallinn-graduate (correct persons, one extra identifier column)",
            ],
            "llm-pattern": [
                "exact-commenters-on-cate-posts (undirected commentHasCreator, replyOfPost hop dropped)",
                "bool-justine-safari-post (same reversal as the DDL arm)",
                "hop-johansson-knows-tallinn-graduate (same extra column)",
                "hop-member-forum-tags (sampled: hasInterest chain instead of hasMember)",
            ],
        },
        "total_cost_yuan": round(3 * sum(cost for _n, _s, cost in ARMS if cost) , 4),
    },
    open("/workspace/docs-src/readings/293/r293_cypher_arms.json", "w"),
    indent=2,
)
print("wrote r293_cypher_arms.png / .json")
