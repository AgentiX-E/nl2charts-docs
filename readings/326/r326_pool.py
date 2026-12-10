"""Round 326: the fit on the whole released pool — seven graphs, two arms, one commit.

The headline is a pool rate, but a pool rate hides where it came from: the fit gains where its
evidence exists (a column read whole) and gains least where the column is capped. Both arms were
dispatched on the same day at `44217c9b`, so every bar's difference is one arm against the other and
not one dispatch against a memory.
"""
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

DATA = json.load(open("/workspace/docs-src/readings/326/r326_pair.json"))["pool"]
graphs = DATA["graphs"]

fig, ax = plt.subplots(figsize=(10.6, 5.2))
ys = range(len(graphs))
for i, row in enumerate(graphs):
    control = row["control"] / row["total"] * 100
    resolve = row["resolve"] / row["total"] * 100
    ax.barh(i + 0.19, control, height=0.34, color="#9aa4b2", alpha=0.95)
    ax.barh(i - 0.19, resolve, height=0.34, color="#c0392b", alpha=0.95)
    ax.text(control + 0.6, i + 0.19, f"{row['control']}", va="center", fontsize=8.5, color="#555")
    ax.text(resolve + 0.6, i - 0.19, f"{row['resolve']}", va="center", fontsize=8.5, color="#8d2a20")
    delta = row["resolve"] - row["control"]
    ax.text(101.5, i, "0" if delta == 0 else f"+{delta}" if delta > 0 else f"{delta}",
            va="center", ha="left", fontsize=9.5, color="#c0392b" if delta > 0 else "#777",
            fontweight="bold" if delta >= 8 else "normal")

ax.invert_yaxis()
ax.set_yticks(list(ys))
ax.set_yticklabels([g["graph"] for g in graphs], fontsize=9.5)
ax.set_xlim(50, 108)
ax.set_xlabel("questions answered correctly, % of that graph", fontsize=9.5)
ax.set_title("the fit, on all 2,348 released questions\n"
             "control 1,814 = 77.26%   ·   with the fit 1,860 = 79.22%   ·   67 won / 21 lost, p = 9.2e-07",
             fontsize=10.5, loc="left")
ax.text(101.5, -0.75, "Δ questions", fontsize=8.5, color="#444", ha="left")
fig.legend(["control (mask)", "with the fit (resolve)"], loc="lower right", ncol=2, frameon=False,
           fontsize=9, bbox_to_anchor=(0.98, -0.07))
for s in ["top", "right"]:
    ax.spines[s].set_visible(False)
ax.grid(axis="x", color="#ddd", linewidth=0.6)
ax.set_axisbelow(True)

fig.tight_layout()
fig.savefig("/workspace/docs-src/readings/326/r326_pool.png", dpi=170)
print("ok")
