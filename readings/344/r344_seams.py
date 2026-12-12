"""Round 344: two coupling claims, and the measurement that decideds what survived the swap.

Two panels, one claim each:
  left  — what `npm install @agentix-e/nl2charts-node` used to pull in and what it pulls in now:
          five engine bindings as hard dependencies, one of them imported when the package was
          imported, against two workspace dependencies and five optional drivers.
  right — the same five questions asked of the archived engine and of the fork that replaced it.
          All five answers are identical to the character, including the two that are wrong: a
          multi-label pattern still returns the five nodes of either label where openCypher says
          zero. That is why the refusal stayed instead of being deleted as "the new engine fixed
          it", and why the three quiet deviations are still pinned by the conformance suite.
"""
import json
import subprocess

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

ROOT = "/workspace/nl2charts"
HERE = "/workspace/docs-src/readings/344"
OUT = "r344_seams.png"

INK, GREY, AMBER, GREEN, BLUE = "#2c3e50", "#dfe4ea", "#b9770e", "#1e8449", "#2e6da4"

ENGINES = {"@duckdb/node-api", "pg", "mysql2", "oxigraph", "kuzu", "lbug"}


def package_json(rev=None):
    if rev is None:
        with open(f"{ROOT}/packages/node/package.json", encoding="utf-8") as handle:
            return json.load(handle)
    raw = subprocess.run(
        ["git", "-C", ROOT, "show", f"{rev}:packages/node/package.json"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return json.loads(raw)


def source(rev):
    path = "packages/node/src/duckdb.ts"
    if rev is None:
        with open(f"{ROOT}/{path}", encoding="utf-8") as handle:
            return handle.read()
    return subprocess.run(
        ["git", "-C", ROOT, "show", f"{rev}:{path}"], capture_output=True, text=True, check=True
    ).stdout


before = package_json("HEAD")
after = package_json(None)
before_hard = sorted(name for name in before["dependencies"] if name in ENGINES)
before_optional = sorted(before.get("optionalDependencies", {}))
after_hard = sorted(name for name in after["dependencies"] if name in ENGINES)
after_optional = sorted(after["optionalDependencies"])

# The figure quotes the manifests, so it refuses to draw if they moved underneath it.
assert before_hard == ["@duckdb/node-api", "kuzu", "mysql2", "oxigraph", "pg"], before_hard
assert before_optional == []
assert after_hard == [], after_hard
assert after_optional == ["@duckdb/node-api", "lbug", "mysql2", "oxigraph", "pg"], after_optional
assert "kuzu" not in after_optional, "the archived engine must not be a dependency"
EAGER = "from '@duckdb/node-api'"
assert source("HEAD").splitlines()[0].startswith("import") and EAGER in source("HEAD").splitlines()[0]
assert EAGER not in source(None), "the binding must not be imported at module load"

with open(f"{HERE}/r344_engine_parity.json", encoding="utf-8") as handle:
    parity = json.load(handle)
kuzu = parity["engines"]["kuzu"]
ladybug = parity["engines"]["ladybug"]
assert kuzu["version"] == "0.11.3" and ladybug["version"] == "0.14.3"


def rows(engine, key):
    return engine["readings"][key]["rows"]


def same(left, right):
    return json.dumps(left, sort_keys=True) == json.dumps(right, sort_keys=True)


for name in ("kuzu", "ladybug"):
    assert len(rows(parity["engines"][name], "multi-label")) == 5, "openCypher says 0"
    assert rows(parity["engines"][name], "substring-zero")[0]["s"] == ""
    assert set(rows(parity["engines"][name], "node-identity")[0]["i"]) == {"offset", "table"}
    assert set(rows(parity["engines"][name], "relationship-value")[0]["r"]) >= {"_src", "_dst", "_label", "_id"}

QUESTIONS = [
    ("multi-label", "MATCH (c:City:Country)", "5 rows", "5 rows"),
    ("multi-label-reversed", "MATCH (c:Country:City)", "5 rows", "5 rows"),
    ("substring-zero", 'substring("Beijing", 0, 3)', '""', '""'),
    ("node-identity", "id(c)", "{offset, table}", "{offset, table}"),
    ("relationship-value", "RETURN r", "{_src, _dst, …}", "{_src, _dst, …}"),
]
for key, _label, _left, _right in QUESTIONS:
    assert same(rows(kuzu, key), rows(ladybug, key)), key
# The union's row order follows the pattern's own label order on both engines: `(:City:Country)`
# lists the countries first. Order is not part of an answer here, but a `LIMIT` would make it one.
assert rows(kuzu, "multi-label")[0]["id"].startswith("k")
assert rows(ladybug, "multi-label")[0]["id"].startswith("k")

figure, (left, right) = plt.subplots(1, 2, figsize=(14.6, 5.6), gridspec_kw={"width_ratios": [0.92, 1.3]})

# ---- left: the install footprint ---------------------------------------------------------------
ax = left
ax.set_xlim(0, 10)
ax.set_ylim(0, 10)
ax.axis("off")
ax.text(0, 9.6, "what an install pulls in", fontsize=13, color=INK, weight="bold")
ax.text(0, 9.1, "@agentix-e/nl2charts-node", fontsize=10, color="#7f8c8d", family="monospace")

WIDTH = 0.95
for label, hard, optional, eager, y in (
    ("round 343", len(before_hard), len(before_optional), 1, 6.6),
    ("round 344", len(after_hard), len(after_optional), 0, 3.55),
):
    ax.text(0, y + 0.95, label, fontsize=11, color=INK)
    hard_w = hard * WIDTH
    optional_w = optional * WIDTH
    if hard:
        ax.add_patch(Rectangle((0, y), hard_w, 0.52, color="#c0392b"))
        ax.text(hard_w / 2, y + 0.26, f"{hard} hard", ha="center", va="center", color="white", fontsize=10)
    if optional_w > 0:
        ax.add_patch(Rectangle((hard_w, y), optional_w, 0.52, facecolor=GREY, edgecolor="#b2bec3"))
        ax.text(hard_w + optional_w / 2, y + 0.26, f"{optional} optional", ha="center", va="center", color=INK, fontsize=10)
        ax.text(hard_w + optional_w + 0.25, y + 0.26, "engines", va="center", fontsize=9, color="#7f8c8d")
    else:
        ax.text(hard_w + 0.22, y + 0.26, "0 optional", va="center", fontsize=10, color=INK)
    ax.text(0, y - 0.42, f"loaded by `import` of the package itself: {eager}", fontsize=9.5,
            color="#c0392b" if eager else GREEN)

ax.text(0, 1.9, "the eager one:", fontsize=9.5, color="#7f8c8d")
ax.text(0, 1.45, "import { DuckDBInstance } from '@duckdb/node-api'", fontsize=9, color=INK, family="monospace")
ax.text(0, 1.0, "now:", fontsize=9.5, color="#7f8c8d")
ax.text(0.72, 1.0, "importOptionalDriver('@duckdb/node-api', …) in the factory", fontsize=9, color=INK, family="monospace")

# ---- right: the fork kept the behaviour ---------------------------------------------------------
ax = right
ax.set_xlim(0, 12.2)
ax.set_ylim(0, 10)
ax.axis("off")
ax.text(0, 9.6, "the fork did not fix the answers", fontsize=13, color=INK, weight="bold")
ax.text(0, 9.1, "5 questions, both engines, 3 Cities + 2 Countries, in process", fontsize=10, color="#7f8c8d")

ax.text(4.0, 8.35, "Kùzu 0.11.3", fontsize=10.5, color=INK, weight="bold")
ax.text(7.45, 8.35, "LadybugDB 0.14.3", fontsize=10.5, color=INK, weight="bold")
ax.text(10.75, 8.35, "verdict", fontsize=10.5, color=INK, weight="bold")
for index, (_key, label, left_value, right_value) in enumerate(QUESTIONS):
    y = 7.3 - index * 1.28
    ax.text(0, y + 0.3, label, fontsize=9.5, color=INK, family="monospace")
    for x, value in ((4.0, left_value), (7.45, right_value)):
        ax.add_patch(Rectangle((x - 0.15, y), 3.05, 0.62, facecolor=GREY, alpha=0.55, edgecolor="#b2bec3", linewidth=0.8))
        ax.text(x + 1.37, y + 0.31, value, ha="center", va="center", fontsize=9.5, color=INK, family="monospace")
    ax.text(10.85, y + 0.31, "identical", ha="center", va="center", fontsize=9, color="#7f8c8d")

ax.text(0, 0.75, "openCypher: (:City:Country) is an intersection — 0 rows. Both engines answer 5.", fontsize=9.5, color="#c0392b")
ax.text(0, 0.32, "that union's row order follows the pattern on both: (:City:Country) lists countries first.", fontsize=9, color="#7f8c8d")

figure.text(0.012, 0.015, "Sources: packages/node/package.json at HEAD vs working tree; readings/344/r344_engine_parity.json "
            "(both bindings imported from the pnpm store and run in-process). ¥0.", fontsize=8, color="#7f8c8d")
figure.subplots_adjust(left=0.03, right=0.985, top=0.97, bottom=0.09, wspace=0.12)
figure.savefig(OUT, dpi=170)
print("wrote", OUT)
