"""The fourth usability reading: nine ticket questions, two follow-ups and one wrong answer.

Left: per-question verdict and steps for the round-361 live run on the `ux-tickets` fixture
(run 49415777187, head a881aa36, deepseek-chat). The two follow-up questions carry the prior
question and answer as conversation context; t09 asks for the average of the categorical
`priority` column, gets SQLite's coercion 0.0, and is judged incorrect by the fixed gold.
Right: cost by price tier from the artifact's token counts at deepseek-chat list prices.
"""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

live = json.load(open("/workspace/docs-src/readings/361/ux-tickets.json"))
summary = json.load(open("/workspace/docs-src/readings/361/ux-tickets-summary.json"))

questions = live["questions"]
labels = [q["id"].split("-", 1)[1] for q in questions]
steps = [q["steps"] for q in questions]
verdicts = [q["verdict"] for q in questions]

fig, (left, right) = plt.subplots(1, 2, figsize=(12.6, 5.4), gridspec_kw={"width_ratios": [1.65, 1.0]})
ys = list(range(len(questions)))[::-1]
colors = ["#1f6feb" if v == "correct" else ("#cf222e" if v == "incorrect" else "#9a6700") for v in verdicts]
left.barh(ys, steps, color=colors, height=0.6, zorder=2)
for y, q in zip(ys, questions):
    tag = q["verdict"]
    if q.get("followUpOf"):
        tag += f" (follow-up of {q['followUpOf'].split('-')[0]})"
    left.text(q["steps"] + 0.03, y, f"{tag} — {q['steps']} step", va="center", fontsize=7.4, color="#212529")
left.set_yticks(ys)
left.set_yticklabels(labels, fontsize=7.6)
left.set_xlim(0, 3.4)
left.set_xticks([0, 1, 2, 3])
left.set_xlabel("client steps to a terminal answer", fontsize=8.4)
left.set_title("ux-tickets: 8 correct, 1 incorrect, 0 unanswered", fontsize=10.2, loc="left", pad=10)
left.grid(axis="x", color="#e9ecef", lw=0.8, zorder=0)
left.tick_params(axis="x", labelsize=8)

s = summary["summary"]
price = summary["price"]
noncached = s["totalPromptTokens"] - s["totalCachedPromptTokens"]
parts = [
    ("non-cached prompt", noncached, price["inputPerM"], "#1f6feb"),
    ("cached prompt", s["totalCachedPromptTokens"], price["cachedPerM"], "#9ecbff"),
    ("completion", s["totalCompletionTokens"], price["outputPerM"], "#8250df"),
]
costs = [n * p / 1e6 for _, n, p, _ in parts]
bars_y = [2.0, 1.0, 0.0]
right.barh(bars_y, costs, color=[c for *_, c in parts], height=0.58, zorder=2)
for y, (name, n, p, _), c in zip(bars_y, parts, costs):
    right.text(c + 0.0005, y, f"¥{c:.4f}  ({n:,} tok × ¥{p}/M)", va="center", fontsize=7.6, color="#212529")
right.set_yticks(bars_y)
right.set_yticklabels([name for name, *_ in parts], fontsize=8.0)
right.set_xlim(0, 0.031)
right.set_xticks([0, 0.005, 0.010, 0.015])
right.set_xlabel("CNY per 9-question reading (list price)", fontsize=8.4)
right.set_title(f"the bill by price tier — total ¥{summary['costYuan']:.4f}", fontsize=10.2, loc="left", pad=10)
right.grid(axis="x", color="#e9ecef", lw=0.8, zorder=0)
right.tick_params(axis="x", labelsize=8)

fig.text(0.05, 0.07,
         "t09 \"What is the average priority?\" answered \"The average priority is 0.\": SQLite AVG(text) returns 0.0, so the engine coerced a categorical column into a number; the gold says unanswerable and the verdict is incorrect.",
         fontsize=7.0, color="#212529")
fig.text(0.05, 0.043,
         "Two follow-up pairs (t06 after t05, t08 after t07) passed the earlier question and answer as context and both read correct. 5 failure probes unchanged. 9 questions, 1 fixture, 1 model, 1 run: a usability reading, not a benchmark.",
         fontsize=7.0, color="#495057")
fig.text(0.5, 0.012,
         "Source: AgentiX-E/nl2charts ux-live.yml run 49415777187 (head a881aa36), readings/361/ux-tickets.json; list price input 2 / cached 0.04 / output 8 CNY per million.",
         ha="center", fontsize=6.9, color="#6c757d")
fig.tight_layout(rect=(0, 0.10, 1, 1))
fig.savefig("/workspace/docs-src/charts/r361_ux_tickets.png", dpi=160)
print("ok", costs)
