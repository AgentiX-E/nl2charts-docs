"""Round 288: what the product promises about graph queries, counted.

Two panels, both read directly from the repository's own artifacts:

Left  — the conformance corpus (`packages/node/test/conformance/corpus.ts`): every
        statement that runs against the real engines, by verdict. The point of the
        figure is the absence of a "not measured" band: round 287's report listed five
        forms as unmeasured; three answer, one is refused at the door, one fails in the
        engine with a typed error, and none is a blank.
Right — rule coverage (`uncoveredRules` + `graphGeneratorRules`): the nine generator
        rules and how many golden cases ask each one. Two of them had none until this
        round, which no coverage percentage could report.

No benchmark score appears here: a conformance statement is a claim about a subset of
a language, not a quality measurement, and drawing them on the same axis would be the
kind of figure this repository has spent rounds deleting.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

VERDICT_COLOUR = {
    "answers": "#1e8449",
    "refused at the door": "#b8860b",
    "typed engine error": "#a0522d",
    "unsupported": "#6c8ebf",
}

# dialect -> {verdict: count}
CONFORMANCE = {
    "SPARQL 1.1 (Oxigraph 0.5.13)": {"answers": 43, "refused at the door": 7, "typed engine error": 1, "unsupported": 0},
    "Cypher (Kuzu 0.11.3)": {"answers": 36, "refused at the door": 9, "typed engine error": 3, "unsupported": 1},
}

# rule -> golden cases that pin it, by dialect
RULES = {
    "Cypher": [
        ("ASK_RELATIONSHIP", 1),
        ("COUNT_CLASS", 1),
        ("SUM_PROPERTY", 1),
        ("TABLE_MULTI_MEASURE", 1),
        ("SERIES_SINGLE_MEASURE", 2),
        ("PROPERTY_QUERY", 1),
    ],
    "SPARQL": [
        ("ASK_PREDICATE", 1),
        ("COUNT_CLASS", 1),
        ("PROPERTY_QUERY", 1),
    ],
}

fig, (left, right) = plt.subplots(1, 2, figsize=(13.2, 4.9), gridspec_kw={"width_ratios": [1.15, 1]})

# ── left: the corpus by verdict, grouped so every count is readable at the end of its bar
verdicts = list(VERDICT_COLOUR)
height = 0.19
for offset, dialect in enumerate(CONFORMANCE):
    for index, verdict in enumerate(verdicts):
        count = CONFORMANCE[dialect][verdict]
        row = offset + (index - 1.5) * height
        bar = left.barh(row, count, height=height, color=VERDICT_COLOUR[verdict])
        left.text(count + 0.6, row, str(count), va="center", fontsize=9,
                  color="#333333" if count else "#999999")

left.set_yticks(range(len(CONFORMANCE)))
left.set_yticklabels(list(CONFORMANCE), fontsize=10)
left.set_xlabel("statements with a verdict (100 in total)", fontsize=10)
left.set_title("Conformance corpus: no statement is a blank", fontsize=11, loc="left")
left.set_xlim(0, 52)
left.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=c) for c in VERDICT_COLOUR.values()],
            labels=verdicts, loc="upper center", bbox_to_anchor=(0.5, -0.17),
            ncol=4, fontsize=8.5, frameon=False, handlelength=1.2, columnspacing=1.2)
left.grid(axis="x", alpha=0.25)
left.set_axisbelow(True)

# ── right: how many golden cases ask each rule
names = [f"{dialect.lower()}: {rule}" for dialect, rules in RULES.items() for rule, _ in rules]
counts = [count for _, rules in RULES.items() for _, count in rules]
colours = ["#1e8449" if count > 0 else "#c0392b" for count in counts]
bars = right.barh(range(len(names)), counts, color=colours, height=0.6)
for bar, count in zip(bars, counts):
    right.text(bar.get_width() + 0.05, bar.get_y() + bar.get_height() / 2, str(count),
               va="center", fontsize=9.5)
right.set_yticks(range(len(names)))
right.set_yticklabels(names, fontsize=8.5)
right.invert_yaxis()
right.set_xlim(0, 2.9)
right.set_xlabel("golden cases that pin the rule (0 = uncovered, fails the build)", fontsize=9.5)
right.set_title("Rule coverage: 9 of 9 rules asked (was 7 of 9)", fontsize=11, loc="left")
right.grid(axis="x", alpha=0.25)
right.set_axisbelow(True)

fig.suptitle("Round 288 — the support surface, counted (¥0: no model was called)",
             fontsize=12, x=0.012, ha="left")
fig.tight_layout(rect=(0, 0.02, 1, 0.93))
fig.savefig("r288_conformance_surface.png", dpi=160)
print("wrote r288_conformance_surface.png")
