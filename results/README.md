# Experiment results

The original five-deal pilot is retained in benchmark_results.csv,
benchmark_results_summary.csv, benchmark_results_metadata.json and graphs/.
Those files were produced before research instrumentation was added.

The two new study directories hold the matched-profile and expanded baseline
runs, and each contains:
- runs.csv — per-deal metrics and diagnostics
- summary.csv — win rate, mean runtime, memory, expanded states, winning length
- metadata.json — seed list, weights, platform and budgets
- search_traces.csv — bounded early frontier expansion sequence
- best_paths.jsonl — legal best-progress paths (not necessarily solutions)
- failures.csv — termination reasons and observed signals, not causal claims
- decision_comparison.csv — first incoming move and counts of move types
- diagnostic_summary.csv — aggregate depth, duplicate counts and progress
- graphs/ — seven PNG charts

From the project root, regenerate the analysis with:
```bash
python -m results.plot_analysis results/weight_study
python -m results.plot_analysis results/expanded_study
```

See ../README.md for the exact experiment commands and custom weight options.
