"""Round 319: a list column read as one — nine questions, three arms, two mechanisms."""
import json, math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


TMP = "/workspace/tmp/r319"

def verdicts(name):
    d = json.load(open(f"{TMP}/{name}/real-nba.json"))
    return {c["qid"]: c["correct"] for c in d["cases"]}, d

N, node = verdicts("node")
L, lst = verdicts("list")
T, tight = verdicts("list2")
D, ddl = verdicts("listddl")

FAMILY = ["eec765d7", "54f574bd", "a0e95770", "cda3e6ed", "25f770ce",
          "6544cdcb", "e66f1f03", "a657a788", "a7bfa0a6"]
SHAPE = {"eec765d7": "member", "a657a788": "member", "a0e95770": "member",
         "54f574bd": "unwind", "cda3e6ed": "unwind", "25f770ce": "unwind",
         "6544cdcb": "unwind", "e66f1f03": "unwind", "a7bfa0a6": "—"}
qid = {q[:8]: q for q in N}
rows = [FAMILY[i] for i in range(len(FAMILY))]

fig, (ax, ax2) = plt.subplots(1, 2, figsize=(13.6, 5.6), gridspec_kw={"width_ratios": [1.3, 1]})

ax.set_xlim(0, 4.4); ax.set_ylim(-0.6, len(rows) - 0.4)
ax.invert_yaxis()
for i, short in enumerate(rows):
    q = qid[short]
    for j, (src, col) in enumerate([(N, "#9aa4b2"), (L, "#c0392b"), (T, "#8d2a20"), (D, "#2c6fb5")]):
        ok = src[q]
        ax.plot([j + 0.5], [i], marker="o" if ok else "x", markersize=13 if ok else 11,
                color=col, markeredgewidth=2.1 if not ok else 0, alpha=0.95 if ok else 0.8)
    ax.text(4.02, i, SHAPE[short], va="center", ha="left", fontsize=9.5, color="#444")
ax.set_yticks(range(len(rows)))
ax.set_yticklabels([f"`{s}`" for s in rows], fontsize=9.5, family="monospace")
ax.set_xticks([0.5, 1.5, 2.5, 3.5])
ax.set_xticklabels(["llm-node", "llm-list", "llm-list\n(narrowed)", "llm-listddl"], fontsize=9.5)
ax.set_title("the nine residuals the family names\n● the shipped answer   ✕ not", fontsize=11, loc="left")
for s in ["top", "right", "left"]:
    ax.spines[s].set_visible(False)
ax.tick_params(axis="y", length=0)

def wilson(k, n, z=1.96):
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (c - h) * 100, (c + h) * 100

arms = [("llm-node\n(control)", 208, "#9aa4b2"), ("llm-list\n+2 rewrites", 217, "#c0392b"),
        ("llm-list\nnarrowed", 215, "#8d2a20"), ("llm-listddl\nSTRING[] in prompt", 212, "#2c6fb5")]
xs = range(len(arms))
for x, (label, k, col) in zip(xs, arms):
    lo, hi = wilson(k, 270)
    ax2.bar(x, k / 270 * 100, width=0.56, color=col, alpha=0.88, hatch="//" if x == 2 else None)
    ax2.plot([x, x], [lo, hi], color="#222", linewidth=1.4)
    ax2.plot([x - 0.06, x + 0.06], [hi, hi], color="#222", linewidth=1.4)
    ax2.plot([x - 0.06, x + 0.06], [lo, lo], color="#222", linewidth=1.4)
    ax2.text(x, hi + 0.9, f"{k}/270\n{k/270*100:.2f}%", ha="center", fontsize=9.5)
ax2.set_xticks(list(xs)); ax2.set_xticklabels([a[0] for a in arms], fontsize=9.5)
ax2.set_ylim(65, 90); ax2.set_ylabel("execution accuracy (%)", fontsize=10)
ax2.set_title("three passes, ¥5.63 for the four reads\nvs node  +12/−3 p=0.035  ·  +10/−3 p=0.092\n+11/−7 p=0.48  (the prompt, not the rewrite)", fontsize=9.8, loc="left")
for s in ["top", "right"]:
    ax2.spines[s].set_visible(False)
ax2.grid(axis="y", color="#e6e6e6", linewidth=0.8)
ax2.set_axisbelow(True)

fig.subplots_adjust(bottom=0.20, top=0.83, left=0.09, right=0.985, wspace=0.26)
fig.text(0.10, 0.030,
         "Round 319 · `nba` shard of CypherBench, the released graph, deepseek-chat. The rewrite costs 470,466 prompt tokens on both arms — the same to the digit.\n"
         "`35d4cf0b` is the one loss the flatten caused (it passes on the control and only the flatten breaks it), and the narrowed rule fixes it — the hatched bar is that rule re-read.",
         fontsize=8.2, color="#555", linespacing=1.5)
fig.savefig("r319_list.png", dpi=200)
print("wrote r319_list.png")
