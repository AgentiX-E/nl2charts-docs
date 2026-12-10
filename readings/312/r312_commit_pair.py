"""Round 312: the same pair of arms, priced once across two commits and once on one.

Left panel — what the rebuilt registry printed first: `llm` read at `3b41430` (before the prompt
repair that stopped rendering a two-endpoint relationship type as two tables) against `llm-trim` read
at `7bc7632` (after it). Seven questions flip one way, none the other, p = 0.016, and the sentence a
reader would write is "the trim transfers to the second graph".

Right panel — the same two arms re-read at one commit, `2f029e4a`: one question flips each way,
p = 1.00, and the sentence is "the trim does not transfer".

The vertical axis is questions agreed with the human query; every dot is one sample of the same
twenty questions, so the four dots of an arm are what a re-read costs in spread.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

INK = "#111827"
MUTED = "#6b7280"
RED = "#b91c1c"
GREEN = "#15803d"

LEFT = {
    "title": "mixed commits — the pairing the registry made",
    "arms": [
        ("llm\n@ 3b41430", [15, 17, 16], MUTED),
        ("llm-trim\n@ 7bc7632", [17, 18, 18], RED),
    ],
    "delta": "+7 / −0   p = 0.016",
    "verdict": "reads as: the trim transfers",
    "colour": RED,
}
RIGHT = {
    "title": "one commit (2f029e4a) — the same two arms",
    "arms": [
        ("llm", [17, 18, 17], MUTED),
        ("llm-trim", [17, 16, 18], GREEN),
    ],
    "delta": "+1 / −2   p = 1.00",
    "verdict": "reads as: the trim does not transfer",
    "colour": GREEN,
}

fig, axes = plt.subplots(1, 2, figsize=(9.6, 4.6), dpi=180, sharey=True)
for ax, panel, xpos in ((axes[0], LEFT, (0.0, 1.0)), (axes[1], RIGHT, (0.0, 1.0))):
    for x, (label, samples, colour) in zip(xpos, panel["arms"]):
        for sample in samples:
            ax.scatter(x + (hash(sample) % 7 - 3) * 0.012, sample, s=46, c=colour, alpha=0.75,
                       edgecolors="white", linewidths=0.8, zorder=3)
        mean = sum(samples) / len(samples)
        ax.plot([x - 0.13, x + 0.13], [mean, mean], color=colour, lw=2.2, zorder=4)
        ax.text(x, 14.4, label, ha="center", va="top", fontsize=8.2, color=colour)
    means = [sum(arm[1]) / len(arm[1]) for arm in panel["arms"]]
    ax.annotate("", xy=(1.0, means[1]), xytext=(0.0, means[0]),
                arrowprops=dict(arrowstyle="-|>", color=panel["colour"], lw=1.4, shrinkA=14, shrinkB=14),
                zorder=2)
    ax.set_xlim(-0.42, 1.42)
    ax.set_ylim(13.6, 19.8)
    ax.set_xticks([])
    ax.set_title(panel["title"], fontsize=9.4, loc="left", color=INK)
    ax.text(0.5, 19.4, panel["delta"], ha="center", fontsize=9.6, color=panel["colour"], weight="bold")
    ax.text(0.5, 15.2, panel["verdict"], ha="center", fontsize=8.4, color=panel["colour"], style="italic")
    ax.grid(axis="y", alpha=0.25, linestyle="--", linewidth=0.6)
    for side in ("top", "right", "bottom"):
        ax.spines[side].set_visible(False)

axes[0].set_ylabel("questions agreed (of 20), one dot per sample")
fig.suptitle("Round 312 · a pair is a claim that two arms differ by one thing — and a commit is not one thing",
             fontsize=10.2, x=0.012, ha="left")
fig.tight_layout(rect=(0, 0.05, 1, 0.94))
fig.text(0.012, 0.018,
         "`3b41430` is the prompt repair; `7bc7632` is the value-linking work that landed on top of it.\n"
         "The baseline was read before the repair and the arm after it, so the left panel's seven flips carry the repair plus the trim.",
         fontsize=7.2, color=MUTED)
fig.savefig("r312_commit_pair.png")
print("wrote r312_commit_pair.png")
