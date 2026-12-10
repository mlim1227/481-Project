"""Run reproducible benchmarks for the Klondike Solitaire search algorithms.

Run from the project root with:
    python -m results.benchmark

Optional example:
    python -m results.benchmark --seeds 10 --max-states 20000 --max-depth 300

Creates:
    results/benchmark_results.csv  (one row per solver/deal)
    results/benchmark_summary.csv  (one row per solver)
"""

import argparse
import csv
import os
from statistics import mean

from solitaire.game import SolitaireGame
from solitaire.rules import get_legal_moves, apply_move
from solitaire.solvers.bfs import solve as solve_bfs
from solitaire.solvers.dfs import solve as solve_dfs
from solitaire.solvers.greedy import solve as solve_greedy
from solitaire.solvers.astar import solve as solve_astar


FIELDS = [
    "seed",
    "algorithm",
    "solved",
    "verified",
    "runtime_seconds",
    "states_explored",
    "solution_length",
    "reason",
]

SUMMARY_FIELDS = [
    "algorithm",
    "deals_tested",
    "verified_wins",
    "failures",
    "win_rate_percent",
    "average_runtime_seconds",
    "average_states_explored",
    "average_solution_length",
]

SOLVERS = [
    ("BFS", solve_bfs),
    ("DFS", solve_dfs),
    ("Greedy", solve_greedy),
    ("A*", solve_astar),
]


def verify_solution(initial_state, solution):
    """Return True only if every move is legal and the replay reaches a win."""
    state = initial_state.copy()

    try:
        for move in solution:
            legal_moves = get_legal_moves(state)
            if move not in legal_moves:
                return False
            state = apply_move(state, move)
    except (KeyError, TypeError, ValueError, IndexError):
        return False

    return state.is_won()


def diagnostic_row(seed, algorithm, result, verified):
    """Normalize a solver result into one CSV-compatible benchmark row."""
    solved = bool(result.get("solved", False))
    reason = result.get("reason", "unknown")
    if solved and not verified:
        reason = "invalid_solution"

    solution_length = result.get("solution_length")
    if verified:
        solution_length = len(result.get("solution") or [])

    return {
        "seed": seed,
        "algorithm": algorithm,
        "solved": solved,
        "verified": bool(verified),
        "runtime_seconds": result.get("runtime", 0.0),
        "states_explored": result.get("states_explored", 0),
        "solution_length": solution_length,
        "reason": reason,
    }


def run_experiments(seeds=None, max_states=50000, max_depth=300):
    """Run all solvers on each identical seeded deal and return raw rows."""
    if seeds is None:
        seeds = list(range(10))

    rows = []
    for seed in seeds:
        initial_state = SolitaireGame(seed=seed).get_state()

        for algorithm, solver in SOLVERS:
            # Solvers also copy their input, but pass a fresh copy to make the
            # isolation between runs explicit.
            result = solver(
                initial_state.copy(),
                max_states=max_states,
                max_depth=max_depth,
            )
            reported_solved = bool(result.get("solved", False))
            verified = (
                verify_solution(initial_state, result.get("solution") or [])
                if reported_solved else False
            )
            rows.append(diagnostic_row(seed, algorithm, result, verified))

    return rows


def summarize(rows):
    """Aggregate raw rows into per-algorithm performance metrics."""
    summaries = []

    for algorithm, _solver in SOLVERS:
        group = [row for row in rows if row["algorithm"] == algorithm]
        if not group:
            continue

        verified_rows = [row for row in group if row["verified"]]
        runtimes = [float(row["runtime_seconds"]) for row in group]
        states = [int(row["states_explored"]) for row in group]
        lengths = [int(row["solution_length"]) for row in verified_rows]

        summaries.append({
            "algorithm": algorithm,
            "deals_tested": len(group),
            "verified_wins": len(verified_rows),
            "failures": len(group) - len(verified_rows),
            "win_rate_percent": round(100.0 * len(verified_rows) / len(group), 2),
            "average_runtime_seconds": round(mean(runtimes), 6),
            "average_states_explored": round(mean(states), 2),
            "average_solution_length": round(mean(lengths), 2) if lengths else "",
        })

    return summaries


def write_csv(path, rows, fields=None):
    """Write dictionaries to CSV, creating the parent directory if needed."""
    if fields is None:
        fields = FIELDS

    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)

    with open(path, "w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description="Benchmark the Solitaire search algorithms.")
    parser.add_argument("--seeds", type=int, default=10,
                        help="Number of sequential seeds to test (default: 10).")
    parser.add_argument("--start-seed", type=int, default=0,
                        help="First seed in the sequence (default: 0).")
    parser.add_argument("--max-states", type=int, default=50000,
                        help="Maximum expanded states per solver/deal (default: 50000).")
    parser.add_argument("--max-depth", type=int, default=300,
                        help="Maximum search depth for every solver (default: 300).")
    args = parser.parse_args()

    if args.seeds < 1:
        parser.error("--seeds must be at least 1")
    if args.max_states < 1:
        parser.error("--max-states must be at least 1")
    if args.max_depth < 0:
        parser.error("--max-depth cannot be negative")

    seeds = range(args.start_seed, args.start_seed + args.seeds)
    rows = run_experiments(seeds, args.max_states, args.max_depth)
    summary = summarize(rows)

    write_csv(os.path.join("results", "benchmark_results.csv"), rows, FIELDS)
    write_csv(os.path.join("results", "benchmark_summary.csv"), summary, SUMMARY_FIELDS)

    print("Benchmark complete.")
    print("Raw results: results/benchmark_results.csv")
    print("Summary:     results/benchmark_summary.csv")
    print("\nSummary:")
    for row in summary:
        print(
            "{algorithm}: {verified_wins}/{deals_tested} verified wins, "
            "{win_rate_percent}% win rate, {average_runtime_seconds}s average runtime, "
            "{average_states_explored} average states explored".format(**row)
        )


if __name__ == "__main__":
    main()
