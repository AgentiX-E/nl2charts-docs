"""Text2SQL (BIRD dev): accuracy vs bill-bearing tokens for ours and refreshed dev rivals.

Round 434 refresh of round 401's chart: adds the round-433 P0 train-warmed live microglia pair
(control 991/1,532 = 64.69% at 412 bill-bearing tokens/case; memory 1,004/1,532 = 65.54% at
418 tokens/case on the dev run, or 3,600 tokens/case amortising the 4,875,543-token warm-up over
the 1,532 dev questions; net wins +13, p = 0.0984, bar not reached) and notes the round-434 P1
semantic-feedback pair on its own 512-question stratum (95 vs 95, net 0, p = 1.0, CNY 4.15).
Published rivals still report no token bill on this split, so they remain on the accuracy axis
with their hosting class (open-source/self-hostable vs closed/cloud API).
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
FRESH = ROOT / "nl2charts/eval/baseline/bird-freshness.json"

INK = "#1f2933"
MUTED = "#7b8794"
OURS = "#c0392b"
CLOSED = "#3b6ea5"
OPEN = "#2e8b57"
GRID = "#dfe3e8"


def main() -> None:
    fresh = json.loads(FRESH.read_text())
    reading = next(r for r in fresh["readings"] if r["run"] == fresh["canonicalRun"])
    tokens = reading["tokens"]
    bill_tokens = tokens["prompt"] - tokens["cached"] + tokens["completion"]
    ours_ex = reading["correct"] / reading["total"] * 100.0

    # (label, dev EX, hosting class, note)
    rivals = [
        ("AskData + GPT-4o (paper)", 78.49, "closed", "training-free agent, cloud API"),
        ("DataGallery-Text2SQL (Huawei)", 78.10, "closed", "2026 entry, unlisted code"),
        ("GrainSQL (Purdue)", 77.77, "closed", "2026 entry, unlisted code"),
        ("Sber Text2SQL", 75.74, "closed", "2026 entry, unlisted code"),
        ("Xiaomi Text2SQL", 73.66, "closed", "2026 entry, unlisted code"),
        ("CHASE-SQL + Gemini-1.5-Pro", 74.90, "closed", "partly trained selector, cloud API"),
        ("Agentar-Scale-SQL (Ant)", 74.90, "open", "code released, hosted LLM"),
        ("DeepEye (HKUST-GZ)", 74.49, "open", "2026 research release"),
        ("MarkovSQL", 75.10, "closed", "2026 entry, unlisted code"),
        ("XiYan-SQL", 73.34, "open", "multi-generator, partly trained selector"),
        ("RAS (Adya AI)", 72.49, "closed", "2026 entry, unlisted code"),
        ("DecoSearch (DeepSeek)", 70.53, "open", "training-free, paper-only mechanisms"),
        ("OpenSearch-SQL + GPT-4o", 69.30, "open", "multi-agent, cloud API"),
        ("this harness, macsql-prompt", ours_ex, "open", "training-free, self-hostable"),
    ]
    rivals = sorted(rivals, key=lambda r: r[1])

    fig, (left, right) = plt.subplots(1, 2, figsize=(13.6, 7.4), gridspec_kw={"width_ratios": [1.0, 1.9]})
    fig.patch.set_facecolor("white")
    fig.suptitle(
        "Text2SQL (BIRD dev, 1,532 questions): accuracy vs. bill-bearing tokens, live microglia pairs and refreshed dev rivals (hosting class)",
        fontsize=10.2, color=INK, y=0.985,
    )

    # Round-433 P0 live pair: (label, dev EX %, bill-bearing tokens per case, note)
    live = [
        ("P0 control", 991 / 1532 * 100.0, 412.26, "no connector, maxRepairs 0"),
        ("P0 memory (dev only)", 1004 / 1532 * 100.0, 417.54, "dev bill-bearing only"),
        ("P0 memory (+ warm-up)", 1004 / 1532 * 100.0, 3600.01, "4,875,543 warm-up tokens amortised / 1,532"),
    ]
    ax = left
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    for spine in ("left", "bottom"):
        ax.spines[spine].set_color(GRID)
    ax.grid(color=GRID, linewidth=0.7)
    ax.set_axisbelow(True)
    ax.scatter([bill_tokens], [ours_ex], s=90, color=OURS, zorder=4)
    ax.annotate(
        f"shipped macsql-prompt\n{ours_ex:.2f}% EX\n{bill_tokens} tokens/case",
        xy=(bill_tokens, ours_ex), xytext=(bill_tokens + 90, ours_ex + 4.2),
        fontsize=8.2, color=INK, arrowprops={"arrowstyle": "-", "color": MUTED, "lw": 0.8},
    )
    ax.scatter([live[0][2]], [live[0][1]], s=60, color=MUTED, marker="s", zorder=3)
    ax.scatter([live[1][2]], [live[1][1]], s=70, color="#d97706", marker="^", zorder=4)
    ax.scatter([live[2][2]], [live[2][1]], s=70, color="#d97706", marker="^", facecolors="none", linewidths=1.4, zorder=3)
    ax.annotate(
        "P0 control 64.69% @ 412",
        xy=(live[0][2], live[0][1]), xytext=(live[0][2] - 300, live[0][1] - 2.4),
        fontsize=7.8, color=MUTED, arrowprops={"arrowstyle": "-", "color": MUTED, "lw": 0.8},
    )
    ax.annotate(
        "P0 memory 65.54% @ 418 (dev)\n3,600 incl. warm-up (net +13, p=0.098)",
        xy=(live[1][2], live[1][1]), xytext=(live[1][2] + 320, live[1][1] + 1.8),
        fontsize=7.8, color=INK, arrowprops={"arrowstyle": "-", "color": MUTED, "lw": 0.8},
    )
    ax.plot([live[1][2], live[2][2]], [live[1][1], live[2][1]], linestyle="--", color="#d97706", linewidth=0.9)
    ax.annotate(
        "P1 semantic slice: 95/512 vs 95/512, net 0, p=1.0, CNY 4.15",
        xy=(0.02, 0.02), xycoords="axes fraction", fontsize=7.4, color=INK,
    )
    ax.set_xlim(0, 3900)
    ax.set_ylim(58, 82)
    ax.set_xlabel("bill-bearing tokens per case", fontsize=9, color=INK)
    ax.set_ylabel("execution accuracy (dev, %)", fontsize=9, color=INK)
    ax.tick_params(colors=INK, labelsize=8)
    ax.set_title("ours (only published token bill on this split)", fontsize=9.5, color=INK)

    ax = right
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    for spine in ("left", "bottom"):
        ax.spines[spine].set_color(GRID)
    ax.grid(axis="x", color=GRID, linewidth=0.7)
    ax.set_axisbelow(True)
    ys = list(range(len(rivals)))
    vals = [r[1] for r in rivals]
    colors = [OURS if "this harness" in r[0] else (OPEN if r[2] == "open" else CLOSED) for r in rivals]
    ax.barh(ys, vals, color=colors, height=0.62)
    for y, (name, val, kind, note) in zip(ys, rivals):
        ax.text(val + 0.5, y, f"{val:.2f}%  [{kind}; {note}]", va="center", fontsize=7.0, color=INK)
    ax.set_yticks(ys)
    ax.set_yticklabels([r[0] for r in rivals], fontsize=7.4, color=INK)
    ax.set_xlim(55, 112)
    ax.set_xlabel("execution accuracy on BIRD dev (%)  —  green: open-source/self-hostable, blue: closed/cloud API", fontsize=8.4, color=INK)
    ax.tick_params(axis="x", colors=INK, labelsize=8)
    ax.set_title("published dev rows refreshed 2026-12-18: no rival publishes a token bill on this split", fontsize=9.2, color=INK)

    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(Path(__file__).with_suffix(".png"), dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    main()
