"""Round 336: Text2Cypher on one board, accuracy and price, and the 7.62 points that are named.

Left: CypherBench, the leaderboard's own test board — 2,348 questions over seven property graphs,
execution accuracy. Cost is a column rather than an axis, because the trained systems publish a
training budget rather than a bill and the prompted ones publish neither; an axis would silently drop
every row that does not disclose a price, and a chart about disclosure is not a chart about a field.

Three of the eight rows are ours, and they are three readings of the same corpus rather than a
tuning curve: 68.06 is the first full-board arm (round 319, `llm-link`, ¥11.81 for the pool), 79.22
is the arm that added value linking, three masked examples and the resolve fit (round 326, ¥15.74),
80.88 is that arm plus the diagnosed empty-result turn (round 329, ¥0.0075 a question at list). Each
step between them is paired question by question against the arm before it — 67 won to 21 lost, then
68 won to 29 lost — so the rise is measured, not assembled from separate samples.

Right: the four systems that matter, on one denominator, as distances rather than bars. CypherGuard's
88.50 is a paper row and a different model (gpt-5.4-mini with database-grounded correction), so the
7.62 points above this repository are not a defect of the corpus or of the comparator; they name a
mechanism this pipeline does not have yet — a candidate query checked against the store before it is
returned — and that is the next arm's hypothesis, at the price of one dispatch.

Every number here is read from `docs/benchmarks.md`; no model was called to draw this.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = Path(__file__).resolve().parent / "r336_text2cypher_two_axes.png"

INK = "#1b1b1b"
MUTED = "#6b6b6b"
GRID = "#dcdcdc"
OURS = "#1f4e79"
PALE = "#7fa5c4"
PROMPTED = "#c98a00"
TRAINED = "#9a9a9a"

# (name, execution accuracy %, kind, cost note)
SYSTEMS = [
    ("CypherGuard (paper, training-free)", 88.50, PROMPTED, "price unpublished"),
    ("this repo — shipped, r330", 80.88, OURS, "¥0.0075 / question (¥0.0033 billed)"),
    ("CypherSmith (trained)", 74.80, TRAINED, "training budget, unpublished"),
    ("Cypher-RI (trained)", 69.59, TRAINED, "training budget, unpublished"),
    ("this repo — first full board, r316/r319", 68.06, PALE, "¥11.81 / 2,348 = ¥0.0050"),
    ("zero-shot baseline (paper)", 63.42, PROMPTED, "price unpublished"),
    ("claude-3.5-sonnet zero-shot", 61.58, PROMPTED, "price unpublished"),
    ("gpt-4o zero-shot", 60.18, PROMPTED, "price unpublished"),
]

# The arms this repository read on the way up, and the pair behind each step.
STEPS = [
    ("r319\nllm-link", 68.06),
    ("r326\n+link·examples·resolve", 79.22),
    ("r329\n+empty turn (shipped)", 80.88),
]


def draw_board(ax: plt.Axes) -> None:
    """Accuracy as bars; the price rides on the label, where nothing can clip it."""
    height = 0.52
    for position, (name, score, colour, cost) in enumerate(SYSTEMS):
        ax.barh(position, score, height=height, color=colour, zorder=3)
        ax.text(score + 0.8, position, f"{score:.2f}", va="center", fontsize=7.6,
                color=INK if colour is OURS else MUTED,
                fontweight="bold" if colour is OURS else "normal")
    ax.set_yticks(range(len(SYSTEMS)))
    ax.set_yticklabels([f"{name}\n{cost}" for name, _, _, cost in SYSTEMS], fontsize=7.0, color=INK)
    ax.invert_yaxis()
    ax.set_xlim(0, 96)
    ax.set_xticks([0, 20, 40, 60, 80])
    ax.set_xlabel("execution accuracy, %", fontsize=8.0, color=MUTED)
    ax.set_title("CypherBench, 2,348 questions over seven graphs — price per question under each label",
                 fontsize=9.6, color=INK, loc="left")
    ax.grid(axis="x", color=GRID, linewidth=0.6, zorder=0)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)


def draw_steps(ax: plt.Axes) -> None:
    """The three readings of one corpus, with the paired count behind each step."""
    xs = [0, 1, 2]
    ys = [score for _, score in STEPS]
    ax.plot(xs, ys, color=OURS, linewidth=1.4, marker="o", markersize=4.5, zorder=3)
    for index, (label, score) in enumerate(STEPS):
        ax.annotate(f"{score:.2f}", (index, score), textcoords="offset points",
                    xytext=(-12, 6) if index == 0 else ((0, 9) if index == 1 else (-10, -13)),
                    ha="right" if index in (0, 2) else "center",
                    fontsize=8.0, color=OURS if index == 2 else INK,
                    fontweight="bold" if index == 2 else "normal")
    ax.annotate("67 won / 21 lost\np = 9.2e-07", (0.5, (ys[0] + ys[1]) / 2 - 3.4), ha="center",
                fontsize=6.8, color=MUTED)
    ax.annotate("68 won / 29 lost\np = 9.3e-05", (1.5, (ys[1] + ys[2]) / 2 + 1.6), ha="center",
                fontsize=6.8, color=MUTED)
    ax.set_xticks(xs)
    ax.set_xticklabels([label for label, _ in STEPS], fontsize=6.9, color=INK)
    ax.set_xlim(-0.35, 2.45)
    ax.set_ylim(63, 90)
    ax.set_ylabel("execution accuracy, %", fontsize=8.0, color=MUTED)
    ax.set_title("one corpus, three readings — each step paired",
                 fontsize=9.6, color=INK, loc="left")
    ax.grid(axis="y", color=GRID, linewidth=0.6, zorder=0)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    # The distance that is left, drawn as the gap rather than described as one.
    ax.annotate("", xy=(2.18, 88.50), xytext=(2.18, 80.88),
                arrowprops={"arrowstyle": "<->", "color": PROMPTED, "linewidth": 1.0})
    ax.text(2.12, 84.7, "7.62pp to\nCypherGuard\n(paper, other model)", fontsize=6.6,
            color=PROMPTED, va="center", ha="right")


def main() -> None:
    plt.rcParams["font.family"] = "DejaVu Sans"
    figure, (left, right) = plt.subplots(
        1, 2, figsize=(12.6, 5.6), gridspec_kw={"width_ratios": [1.55, 1.0]}
    )
    draw_board(left)
    draw_steps(right)
    figure.suptitle(
        "Text2Cypher: 80.88% on the leaderboard's own denominator, for ¥0.0075 a question — 7.62 points below a paper row that names its mechanism",
        fontsize=10.4, color=INK, x=0.02, ha="left", y=0.985,
    )
    figure.text(
        0.02, 0.015,
        "readings: 1,899 / 2,348 = 80.88% EX, PSJS 0.8816, executable 99.40%, three samples, deepseek-chat; seven graphs, every question once.\n"
        "the three blue readings are one corpus at three commits, each step paired against the arm before it — not three samples of one arm.\n"
        "CypherGuard's 88.50 is training-free, a different model, and a mechanism this pipeline lacks (database-grounded correction) — a hypothesis, not a verdict.\n"
        "competitor numbers are the CypherBench paper's table as recorded in docs/benchmarks.md; no model was called to draw this.",
        fontsize=6.4, color=MUTED, family="monospace", linespacing=1.5,
    )
    figure.subplots_adjust(left=0.235, right=0.985, top=0.895, bottom=0.185, wspace=0.26)
    figure.savefig(OUT, dpi=190)
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
