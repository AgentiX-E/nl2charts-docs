"""Round 310: what the empty-result turn bought, on one axis of accuracy and one of cost.

Four readings of the same corpus (cinema, twenty questions, three samples per arm). The horizontal
axis is the charged tokens of one sample; the vertical axis is questions agreed with the human query.
The arrow between the two `llm-retry` points is the same turn with one more sentence in its
diagnosis, which is the whole of this round's causal claim.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ARMS = [
    # label, accuracy, tokens/sample, colour, marker
    ("llm-link\n(no turn)", 18.33, 8729, "#6b7280", "o"),
    ("llm-retry-blind\n(control)", 18.00, 9353, "#b45309", "s"),
    ("llm-retry\nthree causes", 18.00, 9529, "#9ca3af", "D"),
    ("llm-retry\nfour causes", 19.00, 9574, "#b91c1c", "*"),
]

fig, ax = plt.subplots(figsize=(8.2, 5.0), dpi=180)
for label, acc, tok, colour, marker in ARMS:
    ax.scatter(tok, acc, s=140 if marker == "*" else 90, c=colour, marker=marker, zorder=3,
               edgecolors="white", linewidths=1.0)
    ax.annotate(label, (tok, acc), textcoords="offset points", xytext=(9, -4), fontsize=8.2, color=colour)

# The causal arrow: same turn, one more cause named.
ax.annotate("", xy=(9529, 18.00), xytext=(9574, 19.00),
            arrowprops=dict(arrowstyle="-|>", color="#b91c1c", lw=1.4, shrinkA=6, shrinkB=6))
ax.text(9480, 18.52, "the fourth cause", fontsize=8, color="#b91c1c", ha="right", rotation=-62)

ax.set_xlabel("charged tokens per sample (prompt + completion), cinema corpus, 20 questions")
ax.set_ylabel("questions agreed with the human query (mean of 3 samples)")
ax.set_ylim(17.4, 19.5)
ax.set_xlim(8550, 9800)
ax.grid(alpha=0.25, linestyle="--", linewidth=0.6)
ax.set_title("Round 310 · the turn that answers an empty result", fontsize=10.5, loc="left")
for side in ("top", "right"):
    ax.spines[side].set_visible(False)

fig.tight_layout()
fig.savefig("/workspace/docs-src/readings/310/r310_turn.png", bbox_inches="tight")
print("wrote r310_turn.png")
