"""The round-290 Text2Cypher reading: three arms on one corpus, and the published rival readings.

The left panel is the reading this repository took: execution agreement against cost, both measured
on the same twenty questions. The right panel is the only reproducible public comparison available
for Text2Cypher — the Kuzu study's own per-model pass counts over thirty questions — drawn on its own
denominator and clearly separated, because 20 self-contained questions and 30 LDBC-SF1 questions
are two different rulers and a reader who puts them on one axis has been misled by the figure.
"""
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ARMS = [
    ("rules", 3, 20, 0.0),
    ("rules-llm", 5, 20, 0.0058),
    ("llm-first", 13, 20, 0.039),
]

RIVALS = [
    ("gpt-4.1 · json · pruned", 30, 30),
    ("gpt-4.1 · xml · pruned", 30, 30),
    ("gemini-2.0-flash · yaml · pruned", 30, 30),
    ("devstral-medium · json · pruned", 29, 30),
    ("gpt-4.1 · json · full schema", 29, 30),
    ("gemini-2.0-flash · json · full", 27, 30),
    ("gpt-4.1-nano · json · full", 14, 30),
]

fig, (left, right) = plt.subplots(1, 2, figsize=(13.6, 5.4), gridspec_kw={"width_ratios": [1, 1.35]})

for name, passed, total, cost in ARMS:
    x = max(cost, 2e-4)
    left.scatter(x, 100 * passed / total, s=110, zorder=3)
    left.annotate(f"{name}\n{passed}/{total} · ¥{cost:.4f}",
                  (x, 100 * passed / total), textcoords="offset points", xytext=(9, -4), fontsize=9)
left.set_xscale("log")
left.set_xlabel("cost per run, yuan (log scale)")
left.set_ylabel("execution agreement, %")
left.set_title("this repository · 20 questions · self-contained fixture")
left.set_ylim(0, 100)
left.grid(alpha=0.25)

names = [r[0] for r in RIVALS]
scores = [100 * r[1] / r[2] for r in RIVALS]
bars = right.barh(names, scores, color="#4c78a8", alpha=0.85)
right.axvline(100 * 13 / 20, color="#e45756", linestyle="--", linewidth=1.4,
              label="nl2charts llm-first, 13/20 (different corpus)")
right.set_xlim(0, 105)
right.set_xlabel("pass rate, % (the study's own `expected ⊆ found` check)")
right.set_title("Kuzu study · 30 LDBC-SF1 questions · published runs")
right.legend(loc="lower left", fontsize=8, framealpha=0.95)
for bar, score in zip(bars, scores):
    right.text(score + 1, bar.get_y() + bar.get_height() / 2, f"{score:.0f}%", va="center", fontsize=8)
right.grid(axis="x", alpha=0.25)

fig.suptitle("Text2Cypher: asking first wins on our corpus; the published ceiling is 100% on theirs", fontsize=11)
fig.tight_layout()
fig.savefig("r290_cypher_arms.png", dpi=160)
json.dump({"arms": ARMS, "rivals": RIVALS}, open("r290_cypher_arms.json", "w"), indent=1)
print("wrote r290_cypher_arms.png")
