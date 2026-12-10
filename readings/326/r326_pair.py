"""Round 326: the fit measured as its own arm, on the one graph where the store's vocabulary is thinnest.

Two readings of two arms at one commit (`44217c9b`), same 385 questions, same three passes:
`llm-link-exemplar-mask` (control) and `llm-link-exemplar-mask-resolve` (the fit). The left panel is
the arithmetic of the pair as a waterfall — 9 answers recovered by the mechanism, 3 questions won and
5 lost outside it, which is the sampling difference between two dispatches and not the rewrite; the
right panel is the sixteen questions the rewrite actually touched, because "it fired on 16 and 9 of
them now pass" is a fact about a set, not about a rate.
"""
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

TMP = "/workspace/tmp/pair326"
MASK = f"{TMP}/mask/graph-real-fictional_character/real-fictional_character.json"
RES = f"{TMP}/resolve/graph-real-fictional_character/real-fictional_character.json"

mask = json.load(open(MASK))
res = json.load(open(RES))
m = {c["qid"]: c["correct"] for c in mask["cases"]}
r = {c["qid"]: c["correct"] for c in res["cases"]}
fired = [d for d in res["details"] if d.get("rewrites")]
won = [q for q in m if r[q] and not m[q]]
lost = [q for q in m if m[q] and not r[q]]
recovered = sum(1 for d in fired if d["outcome"] == "passed")
elsewhere = len(won) - recovered

fig, (ax, ax2) = plt.subplots(1, 2, figsize=(13.8, 5.4), gridspec_kw={"width_ratios": [1.06, 1]})

# Left: a waterfall with running totals, so every bar is a number the two readings support.
steps = [
    ("mask\n(control)", 0, 222, "#9aa4b2"),
    (f"+{recovered}\nthe fit recovered", 222, 231, "#c0392b"),
    (f"+{elsewhere}\nwon elsewhere", 231, 234, "#e08a7a"),
    (f"-{len(lost)}\nlost elsewhere", 234, 229, "#8d2a20"),
    ("resolve\n(measured)", 0, 229, "#2c6fb5"),
]
ax.set_ylim(196, 240)
for x, (label, start, end, col) in enumerate(steps):
    low, high = min(start, end), max(start, end)
    ax.bar(x, high - low, bottom=low, width=0.6, color=col, alpha=0.92)
    if x == 0 or x == len(steps) - 1:
        ax.text(x, high + 1.0, f"{end}", ha="center", fontsize=11, fontweight="bold", color="#222")
    else:
        # A step's own reading is where the bar stops: above it when it went up, below when it went down.
        going_up = end > start
        ax.text(x, (high + 1.0) if going_up else (low - 1.8), f"{end}", ha="center",
                fontsize=9.5, color="#555")
# The connectors sit on the running total, which is the only line the two arms share.
ax.plot([0.3, 0.7], [222, 222], color="#777", linewidth=1.0, linestyle=(0, (3, 2)))
ax.plot([0.7, 1.3], [231, 231], color="#777", linewidth=1.0, linestyle=(0, (3, 2)))
ax.plot([1.7, 2.3], [234, 234], color="#777", linewidth=1.0, linestyle=(0, (3, 2)))
ax.plot([2.7, 3.3], [229, 229], color="#777", linewidth=1.0, linestyle=(0, (3, 2)))
ax.annotate("+7 net", xy=(3.62, 229), xytext=(3.62, 232.6), ha="center", fontsize=9,
            color="#c0392b", arrowprops=dict(arrowstyle="-|>", color="#c0392b", lw=1.4))
ax.set_xticks(range(len(steps)))
ax.set_xticklabels([s[0] for s in steps], fontsize=9)
ax.set_ylabel("questions answered correctly (of 385)", fontsize=9.5)
ax.set_title("fictional_character, both arms at 44217c9b\n222 → 229 = 57.66% → 59.48% EX, PSJS 0.7082 → 0.7399",
             fontsize=10.5, loc="left")
for s in ["top", "right"]:
    ax.spines[s].set_visible(False)

# Right: the sixteen questions the rewrite touched, one row each, by what the statement did after it.
order = {"passed": 0, "failed": 1, "unexecutable": 2, "rejected": 3}
fired = sorted(fired, key=lambda d: (order[d["outcome"]], d["qid"]))
COLOUR = {"passed": "#c0392b", "failed": "#8d2a20", "unexecutable": "#c9a227", "rejected": "#6b7280"}
ax2.set_xlim(-0.2, 4.3)
ax2.set_ylim(len(fired) + 0.3, -0.9)
for i, d in enumerate(fired):
    col = COLOUR[d["outcome"]]
    ax2.plot([0], [i], marker="o" if d["outcome"] == "passed" else "x", markersize=12,
             color=col, markeredgewidth=2.2)
    ax2.text(0.3, i, d["qid"][:8], va="center", fontsize=8.5, family="monospace", color="#333")
    ax2.text(2.35, i, d["outcome"], va="center", fontsize=8.5, color=col)
    rows = d.get("answerRows")
    ax2.text(4.1, i, "—" if rows is None else f"{rows} row{'s' if rows != 1 else ''}",
             va="center", ha="right", fontsize=8.5, color="#555")
ax2.set_yticks([])
ax2.set_xticks([0, 2.35, 4.1])
ax2.set_xticklabels(["fired", "after the rewrite", "answer rows"], fontsize=9)
ax2.set_title(f"the {len(fired)} questions the fit fired on (all {len(fired)} were wrong under the mask)\n"
              f"{recovered} pass · 4 wrong rows · 2 would not run · 1 refused",
              fontsize=10.5, loc="left")
for s in ["top", "right", "left"]:
    ax2.spines[s].set_visible(False)

fig.tight_layout()
fig.savefig("/workspace/docs-src/readings/326/r326_pair.png", dpi=170)

json.dump({
    "round": 326,
    "graph": "fictional_character",
    "commit": "44217c9b85c0b0f536e1674b16f71c2a273fa7ba",
    "samples": 3,
    "shots": 3,
    "questions": 385,
    "arms": {
        "mask": {"correct": 222, "exPercent": 57.66, "psjs": 0.7082, "executable": 0.9792,
                 "run": 48581890210, "yuan": 2.3665},
        "resolve": {"correct": 229, "exPercent": 59.48, "psjs": 0.7399, "executable": 0.9792,
                    "run": 48581930674, "yuan": 2.3665},
    },
    "pair": {"won": len(won), "lost": len(lost), "mcnemarExactP": 0.1435},
    "fired": {
        "questions": len(fired),
        "passed": recovered,
        "failed": sum(1 for d in fired if d["outcome"] == "failed"),
        "unexecutable": sum(1 for d in fired if d["outcome"] == "unexecutable"),
        "rejected": sum(1 for d in fired if d["outcome"] == "rejected"),
        "allWereWrongUnderMask": all(not m[d["qid"]] for d in fired),
        "winsOutsideFiredSet": elsewhere,
    },
}, open("/workspace/docs-src/readings/326/r326_pair.json", "w"), indent=2, ensure_ascii=False)
print("ok", len(fired), recovered, elsewhere, len(lost))
