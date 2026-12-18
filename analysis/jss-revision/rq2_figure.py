"""RQ2 scatterplots: test count and coverage in the main campaign.

Usage:
  python rq2_figure.py --input data/runs_main.csv --output output/rq2-figure
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import MultipleLocator

TECHNIQUES = ["MIO", "RANDOM", "SMARTS", "WTS"]
STYLES = {
    "MIO": ("#0072B2", "o"),
    "RANDOM": ("#D55E00", "^"),
    "SMARTS": ("#009E73", "s"),
    "WTS": ("#A55E95", "D"),
}
LABELS = {
    "pt": {"x": "Número de testes (NT)", "y": "Cobertura (%)"},
    "en": {"x": "Number of tests (NT)", "y": "Coverage (%)"},
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    with args.input.open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 120
    assert len({(r["algorithm"], r["block"]) for r in rows}) == 120
    assert all(sum(r["algorithm"] == t for r in rows) == 30 for t in TECHNIQUES)

    plt.rcParams.update({
        "font.family": "DejaVu Serif", "font.size": 8,
        "axes.labelsize": 8.5, "axes.titlesize": 9,
        "xtick.labelsize": 7.5, "ytick.labelsize": 7.5,
        "axes.edgecolor": "#777777", "axes.linewidth": 0.6,
        "text.color": "#252525", "axes.labelcolor": "#252525",
        "xtick.color": "#454545", "ytick.color": "#454545",
        "pdf.fonttype": 42, "ps.fonttype": 42, "svg.fonttype": "none",
        "savefig.facecolor": "white",
    })
    outputs = []
    for lang, labels in LABELS.items():
        fig, axes = plt.subplots(1, 2, figsize=(6.9, 2.85), sharex=True)
        fig.subplots_adjust(left=0.085, right=0.985, bottom=0.20,
                            top=0.80, wspace=0.26)
        for ax, criterion, panel in zip(axes, ["RPVC", "RBPC"], ["a", "b"]):
            for technique in TECHNIQUES:
                subset = [r for r in rows if r["algorithm"] == technique]
                color, marker = STYLES[technique]
                ax.scatter(
                    [float(r["NT"]) for r in subset],
                    [float(r[criterion]) for r in subset],
                    color=color, marker=marker, s=22, alpha=0.68,
                    edgecolors="white", linewidths=0.35, zorder=3,
                )
            ax.set_title(f"({panel}) {criterion}", pad=6)
            ax.set_xlabel(labels["x"], labelpad=5)
            ax.set_ylabel(labels["y"], labelpad=4)
            ax.set_xlim(123, 164)
            ax.xaxis.set_major_locator(MultipleLocator(10))
            ax.yaxis.set_major_locator(MultipleLocator(10 if criterion == "RPVC" else 2))
            ax.set_ylim((50, 90) if criterion == "RPVC" else (39, 54))
            ax.grid(True, color="#e3e3e3", linewidth=0.5, zorder=0)
            ax.set_axisbelow(True)
            for spine in ["top", "right"]:
                ax.spines[spine].set_visible(False)
            ax.tick_params(length=3, width=0.6)
        handles = [
            Line2D([], [], linestyle="", marker=STYLES[t][1], label=t,
                   markerfacecolor=STYLES[t][0], markeredgecolor="white",
                   markeredgewidth=0.35, markersize=5)
            for t in TECHNIQUES
        ]
        fig.legend(handles=handles, loc="upper center", ncol=4,
                   bbox_to_anchor=(0.5, 1.0), frameon=False,
                   columnspacing=1.8, handletextpad=0.4)
        for extension in ["pdf", "svg", "png"]:
            target = args.output / f"fig-rq2-correlation-{lang}.{extension}"
            fig.savefig(target, dpi=240, metadata={"Creator": "Matplotlib"} if extension == "pdf" else None)
            outputs.append(str(target))
        plt.close(fig)
    manifest = {
        "status": "rendered_for_manuscript",
        "source": str(args.input),
        "source_sha256": hashlib.sha256(args.input.read_bytes()).hexdigest(),
        "executions": 120, "executions_per_technique": 30,
        "criteria": ["RPVC", "RBPC"],
        "plotting": {
            "x": "NT", "y": "coverage_percent", "point": "one execution",
            "technique": "color and marker shape",
            "jitter": False, "fitted_lines": False,
            "note": "Exact observations; coincident observations can overlap. Panel y-axis ranges differ.",
        },
        "outputs": outputs,
    }
    (args.output / "manifest.json").write_text(json.dumps(manifest, indent=2))
    print(json.dumps({"output": str(args.output), "files": len(outputs)}))


if __name__ == "__main__":
    main()
