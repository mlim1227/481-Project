"""Generate four comparison graphs from recorded benchmark results."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from results.benchmark import summarize


def plot_results(csv_path, output_dir):
    with Path(csv_path).open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    summary = summarize(rows)
    if not summary:
        raise ValueError("No benchmark rows to plot.")
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    names = [row["algorithm"] for row in summary]
    limits = {(row["max_states"], row["time_limit_seconds"]) for row in rows}
    counts = {row["attempts"] for row in summary}
    subtitle = f"{next(iter(counts))} deals per algorithm" if len(counts) == 1 else "See CSV for sample sizes"
    if len(limits) == 1:
        states, seconds = next(iter(limits))
        subtitle += f" | {int(states):,} states / {float(seconds):g}s limit"
    else:
        subtitle += " | Mixed limits (see CSV)"
    colors = ["#3666a5", "#188477", "#cf8a2c", "#8c65aa"]
    metrics = [
        ("runtime", "Mean search runtime", "Seconds", "mean_runtime_seconds", False),
        ("memory", "Mean peak Python memory", "MiB", "mean_peak_memory_mib", False),
        ("states_explored", "Mean states explored", "States", "mean_states_explored", False),
        ("win_rate", "Win rate within search limits", "Percent", "win_rate_percent", True),
    ]
    for filename, title, unit, field, percent in metrics:
        values = [row[field] for row in summary]
        fig, ax = plt.subplots(figsize=(max(7, len(names)*1.25), 5.5 if len(names)>4 else 4.5), layout="constrained")
        bars = ax.bar(names, values, color=[colors[i % len(colors)] for i in range(len(names))], width=.6)
        labels = ([f'{r["wins"]}/{r["attempts"]} ({v:.0f}%)' for r, v in zip(summary, values)]
                  if percent else [f"{v:,.0f}" if unit == "States" else f"{v:.3f}" for v in values])
        ax.bar_label(bars, labels=labels, padding=4)
        if len(names)>4:
            ax.tick_params(axis="x", labelrotation=30)
            for label in ax.get_xticklabels():
                label.set_ha("right")
        ax.set(title=title + "\n" + subtitle, ylabel=unit, ylim=(0, 115 if percent else max(values + [0.001]) * 1.22))
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", alpha=.2)
        ax.set_axisbelow(True)
        fig.savefig(output_dir / f"{filename}.png", dpi=160)
        plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=Path("results/benchmark_results.csv"))
    parser.add_argument("--output-dir", type=Path, default=Path("results/graphs"))
    args = parser.parse_args()
    plot_results(args.input, args.output_dir)


if __name__ == "__main__":
    main()
