"""The deadlock the host broke, drawn from the gate that enforces it.

Every cell comes from `tools/check-layering.mjs` — the same table the build fails on — so the picture
cannot claim something the gate would not enforce. The empty triangle it shows is the point: `mcp`
could not see `node`, `node` could not see `mcp`, and no other package could see both, so nothing in
the tree could construct a runner and a server in the same process.
"""
import json
import subprocess
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

dump = subprocess.run(
    ['node', '--input-type=module', '-e',
     "import('/workspace/nl2charts/tools/check-layering.mjs').then(m => "
     "console.log(JSON.stringify({expected: m.EXPECTED, forbidden: m.FORBIDDEN})))"],
    capture_output=True, text=True, check=True).stdout
rules = json.loads(dump)
names = rules['expected']
forbidden = rules['forbidden']

n = len(names)
grid = np.zeros((n, n))
for row, pkg in enumerate(names):
    blocked = forbidden.get(pkg, [])
    for col, target in enumerate(names):
        if row == col:
            continue
        if '*' in blocked or target in blocked:
            grid[row, col] = 1.0

fig, ax = plt.subplots(figsize=(9.6, 8.0))
ax.imshow(grid, cmap=matplotlib.colors.ListedColormap(['#eef4ea', '#f2c6c2']), vmin=0, vmax=1)
for row in range(n):
    for col in range(n):
        if row == col:
            ax.add_patch(plt.Rectangle((col - .5, row - .5), 1, 1, color='#dadde2'))
            continue
        text = '×' if grid[row, col] else '·'
        ax.text(col, row, text, ha='center', va='center', fontsize=13,
                color='#a4241a' if grid[row, col] else '#6b7280',
                weight='bold' if grid[row, col] else 'normal')
ax.set_xticks(range(n), names, rotation=45, ha='right', fontsize=9)
ax.set_yticks(range(n), names, fontsize=9)
ax.set_xlabel('may not depend on  →', fontsize=9)
ax.set_ylabel('←  package', fontsize=9)
ax.set_title('The layering, as the gate enforces it (round 356: ten packages, 0 violations)',
             fontsize=11, loc='left', weight='bold')
for spine in ax.spines.values():
    spine.set_visible(False)

# The two cells that made the host necessary, called out where they are.
i_mcp, i_node = names.index('mcp'), names.index('node')
ax.add_patch(plt.Rectangle((i_node - .5, i_mcp - .5), 1, 1, fill=False, edgecolor='#1f6feb', lw=2.4))
ax.add_patch(plt.Rectangle((i_mcp - .5, i_node - .5), 1, 1, fill=False, edgecolor='#1f6feb', lw=2.4))
ax.set_xlim(-0.5, n + 3.6)
ax.annotate('mcp ↛ node and node ↛ mcp:\nno library could hold both ends,\nso the server had no caller',
            xy=(i_node + .5, i_mcp), xytext=(n + 0.2, i_mcp + 0.4), fontsize=8.5, color='#1f6feb',
            va='center', arrowprops={'arrowstyle': '->', 'color': '#1f6feb', 'lw': 1.2})
i_cli = names.index('cli')
ax.annotate('`cli`: one forbidden edge —\nit may wire everything else',
            xy=(n - 0.55, i_cli), xytext=(n + 0.2, i_cli), fontsize=8.5, color='#2b8a3e',
            va='center', arrowprops={'arrowstyle': '->', 'color': '#2b8a3e', 'lw': 1.2})

fig.text(0.01, 0.012,
         'Read from tools/check-layering.mjs — the table the build fails on, not a copy. × = forbidden edge, · = allowed.\n'
         '`cli` is the only row with a short list, and that is the whole design: everything a library above `core` is denied,\n'
         'the host is allowed, so a library that wants those edges has to become a host and say so.',
         fontsize=7, color='#4b5563', va='bottom')
fig.tight_layout(rect=(0, 0.06, 1, 1))
fig.savefig('/workspace/r356_layering.png', dpi=165)
print('ok', n, int(grid.sum()))
