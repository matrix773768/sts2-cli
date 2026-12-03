"""Compare train and dev RMSE at matched numbers of optimizer updates."""

from pathlib import Path
import json
import matplotlib

matplotlib.use("Agg")
from matplotlib import pyplot as plt

root = Path(__file__).resolve().parents[2] / "experiments"
dest = root / "m1-rep-12a1"
fig, axes = plt.subplots(1, 2, figsize=(10, 3.7), layout="constrained")
for name, source, color in [
    ("REP-12A", root / "m1-rep-12a/curve-262144.json", "#27628a"),
    ("Per-enemy cross-attention", dest / "training-curve.json", "#be5a22"),
]:
    rows = json.loads(source.read_bytes())["rows"]
    for ax, values in zip(
        axes, [[r["train_rmse"] for r in rows], [r["dev"]["rmse"] for r in rows]]
    ):
        ax.plot([r["step"] for r in rows], values, color=color, label=name, linewidth=1.15)
for ax, title in zip(axes, ["Training batches", "Fixed development worlds"]):
    ax.set(xlabel="Optimizer updates", ylabel="Net loss RMSE (HP)", title=title)
    ax.grid(axis="y", alpha=0.19)
    ax.spines[["top", "right"]].set_visible(False)
axes[1].axvline(20736, ls=":", color=".4", label="Selected update")
axes[1].legend(fontsize=8)
path = dest / "learning-curves.svg"
fig.savefig(path, metadata={"Date": None})
path.write_text(
    "\n".join(l.rstrip() for l in path.read_text(encoding="utf8").splitlines()) + "\n",
    encoding="utf8",
)
