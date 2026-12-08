"""Round 316: the pool on one commit, and what the scope fix moved.

Left panel — every one of the released 2,348 questions over all seven released graphs, in one
dispatch and one commit, with the round-315 reading of each graph beside it. The line between the
two dots is the paired change; the numbers next to it are the gains and the losses, because a net
of +1 can be +11/−10 and those are different facts about a repair.

Right panel — the pooled rate against the table the leaderboard publishes, which is the first time
this repository has a row on that board taken over its own denominator.

Every number is read from the payload; the script refuses to guess one. The 68.06 is the majority
of three passes, not the mean of the three per-pass rates, and the two differ by 0.8pp.
"""
import json
import sys
import textwrap

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

INK = "#111827"
MUTED = "#6b7280"
RED = "#b91c1c"
GREEN = "#15803d"
PALE = "#e5e7eb"
ACCENT = "#1d4ed8"


def main(out: str, payload: dict) -> None:
    graphs = payload["graphs"]
    pooled = payload["pooled"]
    rivals = payload["rivals"]

    fig, (left, right) = plt.subplots(1, 2, figsize=(12.4, 5.6), gridspec_kw={"width_ratios": [1.55, 1]})

    # Ascending, because matplotlib draws y upward: the best graph ends up at the top.
    ordered = sorted(graphs, key=lambda row: row["after"])
    names = [row["graph"] for row in ordered]
    for index, row in enumerate(ordered):
        y = index
        start = row["before"] / row["total"]
        end = row["after"] / row["total"]
        left.plot([start, end], [y, y], color=PALE, linewidth=6, solid_capstyle="round", zorder=1)
        left.scatter([start], [y], s=58, color=MUTED, zorder=3)
        left.scatter([end], [y], s=58, color=GREEN, zorder=4)
        delta = row["after"] - row["before"]
        colour = GREEN if delta > 0 else (RED if delta < 0 else MUTED)
        # Left of the dot, never on it: the lowest accuracy on this board is 0.58, so the left third
        # of every row is empty and stays empty whatever the reading does.
        left.text(
            0.012,
            y,
            f"{row['after']}/{row['total']} · {row['after'] / row['total'] * 100:.2f}% · "
            f"+{row['gained']}/-{row['lost']} ({delta:+d})",
            transform=left.get_yaxis_transform(),
            ha="left",
            va="center",
            fontsize=9.2,
            color=colour,
        )
    left.set_yticks(range(len(ordered)))
    left.set_yticklabels([f"{name}\n{row['total']} questions" for name, row in zip(names, ordered)], fontsize=9.6, color=INK)
    left.set_ylim(-0.7, len(ordered) - 0.3)
    left.set_xlim(0, 1)
    left.set_xticks([0, 0.25, 0.5, 0.75, 1.0])
    left.set_xticklabels(["0", "25", "50", "75", "100"], fontsize=10, color=MUTED)
    # The receipt sits outside the data area so it can never sit on a dot.
    left.set_xlim(0, 1.0)
    left.spines["bottom"].set_bounds(0, 1.0)
    left.set_xlabel("execution accuracy, %   ·   grey = round 315, green = round 316", fontsize=10, color=MUTED)
    left.set_title(
        f"seven graphs, {pooled['total']:,} questions, one commit\npooled {pooled['exPercent']:.2f}%"
        f"   ·   paired +{pooled['gained']}/-{pooled['lost']}, McNemar p = {pooled['p']}",
        fontsize=11,
        color=INK,
        loc="left",
    )
    for side in ("top", "right"):
        left.spines[side].set_visible(False)
    left.spines["left"].set_color(PALE)
    left.spines["bottom"].set_color(PALE)
    left.grid(axis="x", color=PALE, linewidth=0.8)
    left.set_axisbelow(True)

    # Bars rather than reference lines: three of the published numbers sit inside 3.2pp of each
    # other, and a label per line at this height collides no matter where it is anchored. A bar chart
    # puts every row on its own baseline and the one bar this repository owns in green.
    rows = sorted(
        [{"name": rival["system"], "score": rival["score"], "kind": rival["kind"]} for rival in rivals]
        + [{"name": "this repository", "score": pooled["exPercent"], "kind": "ours"}],
        key=lambda row: row["score"],
    )
    colours = [
        GREEN if row["kind"] == "ours" else (RED if row["kind"] == "correction" else (ACCENT if row["kind"] == "trained" else MUTED))
        for row in rows
    ]
    bars = right.barh([f"{row['name']}  ({row['kind']})" for row in rows], [row["score"] for row in rows], color=colours, height=0.6)
    for bar, row in zip(bars, rows):
        weight = "bold" if row["kind"] == "ours" else "normal"
        right.text(row["score"] + 1.2, bar.get_y() + bar.get_height() / 2, f"{row['score']:.2f}", va="center", fontsize=9.6, color=INK, fontweight=weight)
    right.set_xlim(0, 100)
    right.set_xlabel("CypherBench test EX, %", fontsize=10, color=MUTED)
    right.tick_params(axis="x", colors=MUTED, labelsize=9.4)
    right.tick_params(axis="y", colors=INK, labelsize=9.6)
    right.set_title(
        f"the same board, same denominator\n{pooled['cost']:.4f} CNY per question, {pooled['yuan']:.2f} CNY for the pool",
        fontsize=11,
        color=INK,
        loc="left",
    )
    for side in ("top", "right"):
        right.spines[side].set_visible(False)
    right.spines["left"].set_color(PALE)
    right.spines["bottom"].set_color(PALE)
    right.grid(axis="x", color=PALE, linewidth=0.8)
    right.set_axisbelow(True)

    fig.text(0.012, 0.015, "\n".join(textwrap.wrap(payload["detail"], 128)), fontsize=8.2, color=MUTED, linespacing=1.6)
    fig.subplots_adjust(left=0.145, right=0.985, top=0.86, bottom=0.235, wspace=0.28)
    fig.savefig(out, dpi=200)
    print(f"wrote {out}")


if __name__ == "__main__":
    main(sys.argv[2], json.load(open(sys.argv[1])))
