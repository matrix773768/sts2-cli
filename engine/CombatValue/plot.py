"""Plot observed update windows, with HP-unit axes and the shared exposure milestone."""

from pathlib import Path
import json
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

OUT = Path(__file__).resolve().parents[2] / "experiments/m1-rep-12a"


def plot():
    fig, axes = plt.subplots(1, 2, figsize=(10.2, 3.7), sharey=True, constrained_layout=True)
    for n, color in zip([4096, 16384, 65536, 262144], ["#625797", "#c16c30", "#2d7398", "#087155"]):
        r = json.loads((OUT / f"curve-{n}.json").read_bytes())["rows"]
        for ax, y in zip(axes, [[v["train_rmse"] for v in r], [v["dev"]["rmse"] for v in r]]):
            ax.plot([v["presentations"] for v in r], y, color=color, label=f"{n:,}", lw=1.45)
    for ax, title in zip(axes, ["Training batches", "Fixed development worlds"]):
        ax.set_xscale("log", base=2)
        ax.set_xlabel("C observations presented")
        ax.set_title(title, loc="left")
        ax.grid(axis="y", alpha=0.22)
        ax.axvline(262144, c=".6", ls=":", lw=1)
        ax.set_xticks(
            [16384, 65536, 262144, 1048576, 4194304], ["16k", "65k", "262k", "1.05m", "4.19m"]
        )
        ax.spines[["right", "top"]].set_visible(False)
    axes[0].set_ylabel("Remaining net loss RMSE (HP)")
    axes[1].legend(title="Training battles", fontsize=8)
    path = OUT / "learning-curves.svg"
    fig.savefig(path)
    lines = path.read_text(encoding="utf8").splitlines()
    path.write_text("\n".join(line.rstrip() for line in lines) + "\n", encoding="utf8")


if __name__ == "__main__":
    plot()
