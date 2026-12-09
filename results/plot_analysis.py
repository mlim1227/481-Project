"""Render experiment diagnostics and alternative-weight comparisons."""
import argparse
from pathlib import Path
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from results.failure_analysis import analyze, load_csv
from results.plot_results import plot_results


def plot_analysis(directory):
    directory = Path(directory)
    summary = analyze(directory)
    metadata = json.loads((directory / "metadata.json").read_text())
    output = directory / "graphs"
    plot_results(directory / "runs.csv", output)
    names = [r["algorithm"] for r in summary]
    subtitle = (f"{len(metadata['seeds'])} matched deals | "
                f"{metadata['max_states']:,} expansions / {metadata['time_limit_seconds']:g}s")
    fig, ax = plt.subplots(figsize=(9, 5), layout="constrained")
    bottom = [0]*len(names)
    for field, label, color in [("state_limit","State limit","#477ab3"),
                                ("time_limit","Time limit","#e1a147"),
                                ("exhausted","Exhausted","#8a849b"),
                                ("cancelled","Cancelled","#b36e6e")]:
        values = [r[field] for r in summary]
        ax.barh(names, values, left=bottom, label=label, color=color)
        bottom = [a+b for a,b in zip(bottom,values)]
    ax.set(title="Unsuccessful runs by termination reason\n"+subtitle, xlabel="Runs")
    ax.invert_yaxis()
    ax.legend(loc="lower right")
    fig.savefig(output / "failure_reasons.png",dpi=160)
    plt.close(fig)
    fig, axes = plt.subplots(1, 2, figsize=(12, 5), layout="constrained")
    for ax, field, title, color in [
        (axes[0],"mean_max_foundations","Maximum cards in foundations","#188477"),
        (axes[1],"mean_hidden_reduction","Net hidden-card reduction","#3666a5")]:
        values = [r[field] for r in summary]
        bars = ax.barh(names, values, color=color)
        ax.bar_label(bars, fmt="%.1f", padding=3)
        ax.set(title=title, xlabel="Mean across runs", xlim=(0, max(values+[1])*1.25))
        ax.invert_yaxis()
    fig.suptitle("Search progress comparison\n"+subtitle)
    fig.savefig(output / "heuristic_comparison.png",dpi=160)
    plt.close(fig)
    decisions = load_csv(directory / "decision_comparison.csv")
    if decisions:
        fig, ax = plt.subplots(figsize=(9, 5),layout="constrained")
        for name in names:
            group = [float(r["mean_depth"]) for r in decisions if r["algorithm"]==name]
            if group:
                ax.barh(name, sum(group)/len(group),color="#5376a0")
        ax.set(title=f"Mean depth of first {metadata['trace_limit']} expansions\n"+subtitle,
               xlabel="Depth (moves from starting state)")
        ax.invert_yaxis()
        fig.savefig(output / "decision_depth.png",dpi=160)
        plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    plot_analysis(args.directory)


if __name__ == "__main__":
    main()
