"""Run reproducible, bounded comparisons. Execute from the project root."""
import argparse
import csv
import json
import platform
from pathlib import Path
from statistics import mean
from time import perf_counter
from dataclasses import asdict
from math import isfinite

from solitaire.game import SolitaireGame
from solitaire.rules import apply_move, get_legal_moves
from solitaire.solvers import SOLVERS
from solitaire.solvers.measurement import measure

FIELDS = ["algorithm", "seed", "status", "solved", "runtime_seconds",
          "peak_memory_bytes", "states_explored", "states_generated",
          "solution_moves", "max_states", "time_limit_seconds"]
DIAGNOSTIC_FIELDS = ["max_depth", "duplicates", "reopened", "stale_pops",
                     "peak_frontier", "max_foundations", "min_hidden", "initial_hidden",
                     "best_score", "dead_ends", "no_novel_states", "best_path_length"]
FIELDS += DIAGNOSTIC_FIELDS


def diagnostic_row(result):
    d = asdict(result.diagnostics)
    d["best_path_length"] = len(d.pop("best_path"))
    return d


def verify_solution(initial, result):
    """Replay all reported solutions with the actual game rules."""
    if not result.solved:
        if result.moves:
            raise ValueError("An unsuccessful result must not return a solution.")
        return
    state = initial.copy()
    for move in result.moves:
        if move not in get_legal_moves(state):
            raise ValueError(f"Solver returned illegal move: {move}")
        state = apply_move(state, move)
    if not state.is_won():
        raise ValueError("Solver returned a non-winning solution.")


def run_experiments(seeds, algorithms, max_states=5000, time_limit=10.0):
    """Each algorithm receives an identical, independently dealt board."""
    rows = []
    for seed in seeds:
        for name in algorithms:
            initial = SolitaireGame(seed=seed).get_state()
            key = initial.get_key()
            measured = measure(SOLVERS[name], initial,
                               max_states=max_states, time_limit=time_limit)
            result = measured.result
            if initial.get_key() != key:
                raise ValueError(f"{name} mutated the initial state")
            verify_solution(initial, result)
            row = dict(algorithm=name, seed=seed, status=result.status,
                       solved=int(result.solved), runtime_seconds=result.runtime_seconds,
                       peak_memory_bytes=measured.peak_memory_bytes,
                       states_explored=result.states_explored,
                       states_generated=result.states_generated,
                       solution_moves=len(result.moves) if result.solved else "",
                       max_states=max_states, time_limit_seconds=time_limit,
                       **diagnostic_row(result))
            rows.append(row)
            print(f"{name:6} seed={seed:<4} {result.status:<12} "
                  f"{result.states_explored:>6} states  {result.runtime_seconds:.3f}s",
                  flush=True)
    return rows


def summarize(rows):
    summary = []
    for name in dict.fromkeys(row["algorithm"] for row in rows):
        group = [row for row in rows if row["algorithm"] == name]
        wins = [row for row in group if int(row["solved"])]
        summary.append(dict(
            algorithm=name, attempts=len(group), wins=len(wins),
            win_rate_percent=100 * len(wins) / len(group),
            mean_runtime_seconds=mean(float(row["runtime_seconds"]) for row in group),
            mean_peak_memory_mib=mean(int(row["peak_memory_bytes"]) for row in group) / 2**20,
            mean_states_explored=mean(int(row["states_explored"]) for row in group),
            mean_solution_moves=mean(int(row["solution_moves"]) for row in wins) if wins else "",
        ))
    return summary


def write_csv(path, rows, fields):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", nargs="+", type=int, default=list(range(5)))
    parser.add_argument("--algorithms", nargs="+", choices=SOLVERS, default=list(SOLVERS))
    parser.add_argument("--max-states", type=int, default=5000)
    parser.add_argument("--time-limit", type=float, default=10.0)
    parser.add_argument("--output", type=Path, default=Path("results/benchmark_results.csv"))
    args = parser.parse_args()
    if args.max_states < 1 or not isfinite(args.time_limit) or args.time_limit <= 0:
        parser.error("limits must be positive")
    if len(set(args.seeds)) != len(args.seeds) or len(set(args.algorithms)) != len(args.algorithms):
        parser.error("seeds and algorithms must not contain duplicates")
    start = perf_counter()
    rows = run_experiments(args.seeds, args.algorithms, args.max_states, args.time_limit)
    write_csv(args.output, rows, FIELDS)
    summary = summarize(rows)
    write_csv(args.output.with_name(args.output.stem + "_summary.csv"), summary, list(summary[0]))
    metadata = {
        "seeds": args.seeds, "algorithms": args.algorithms,
        "max_states": args.max_states, "time_limit_seconds": args.time_limit,
        "python": platform.python_version(), "platform": platform.platform(),
        "search_information": "full", "move_cost": 1,
        "memory": "peak traced Python allocations in bytes, not total process RSS",
        "runtime": "solver elapsed seconds, with tracemalloc enabled",
        "states_explored": "non-stale states removed from frontier, including a goal",
    }
    args.output.with_name(args.output.stem + "_metadata.json").write_text(
        json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    print(f"Saved {len(rows)} runs in {perf_counter()-start:.2f}s to {args.output}")


if __name__ == "__main__":
    main()
