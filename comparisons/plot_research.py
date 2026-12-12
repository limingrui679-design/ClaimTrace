"""Render the public figure from the committed results with matplotlib."""

import csv
from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

bg, ink, acc, aux = ("#eff7f3", "#16322f", "#086956", "#99502a")
with Path(__file__).with_name("verification-priority.csv").open() as fp:
    rows = list(csv.DictReader(fp))
plt.rcParams.update(
    {
        "font.size": 12,
        "font.family": "DejaVu Sans",
        "text.color": ink,
        "axes.labelcolor": ink,
        "xtick.color": ink,
        "ytick.color": ink,
    }
)
fig, ax = plt.subplots(figsize=(10.5, 4.05), facecolor=bg)
fig.subplots_adjust(left=0.13, right=0.95, top=0.77, bottom=0.2)
ax.set_facecolor(bg)
fig.text(
    0.055,
    0.92,
    "100 oversight slots · 50% exploration".upper(),
    fontsize=10,
    fontweight="bold",
    color=acc,
)
fig.text(
    0.055,
    0.83,
    "Uncertainty remaining after label checks",
    fontsize=20,
    fontweight="bold",
)
ax.spines[:].set_visible(False)
d = [r for r in rows if r["review_slots"] == "100" and r["exploration_share"] == "0.5"]
x = [int(r["declarations_checked"]) for r in d]
for k, c, l in [
    ("uniform_mean_width", aux, "Uniform order (mean)"),
    ("targeted_width", acc, "Priority order"),
]:
    ax.plot(x, [float(r[k]) for r in d], color=c, marker="o", ms=4, label=l, lw=2)
ax.set_ylabel("Interval width (cases)")
ax.set_xlabel("Declarations checked")
ax.legend(frameon=False)
fig.savefig(
    Path(__file__).resolve().parents[1] / "showcase/comparison.png",
    dpi=125,
    facecolor=bg,
)
plt.close(fig)
