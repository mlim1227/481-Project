"""Analyze unsuccessful runs and compare early expansion decisions."""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path
from statistics import mean

from results.benchmark import write_csv
from solitaire.game import SolitaireGame
from solitaire.rules import apply_move, get_legal_moves
from solitaire.solvers.heuristics import features


def load_csv(path):
    with Path(path).open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def verify_best_paths(directory, runs):
    """Verify each exported progress path with the original legal-move engine."""
    indexed = {(r["algorithm"], int(r["seed"])): r for r in runs}
    seen = set()
    for line in (Path(directory) / "best_paths.jsonl").read_text().splitlines():
        record = json.loads(line)
        key = record["algorithm"], record["seed"]
        if key in seen:
            raise ValueError(f"Duplicate path: {key}")
        seen.add(key)
        row = indexed[key]
        state = SolitaireGame(seed=record["seed"]).get_state()
        for move in record["moves"]:
            if move not in get_legal_moves(state):
                raise ValueError(f"Illegal best-progress path: {key}")
            state = apply_move(state, move)
        if len(record["moves"]) != int(row["best_path_length"]):
            raise ValueError(f"Path length mismatch: {key}")
        if features(state).foundations != int(row["max_foundations"]):
            raise ValueError(f"Path progress mismatch: {key}")
        if int(row["solved"]) and not state.is_won():
            raise ValueError(f"Winning path did not win: {key}")
    if seen != set(indexed):
        raise ValueError("Missing best-progress paths")


def failure_rows(runs):
    output = []
    for r in runs:
        if int(r["solved"]):
            continue
        signals = []
        if int(r["max_foundations"]) == 0:
            signals.append("no foundation progress")
        if int(r["min_hidden"]) == int(r["initial_hidden"]):
            signals.append("no net hidden-card reduction")
        if int(r["duplicates"]) > 0:
            signals.append("duplicate successors pruned")
        if int(r["dead_ends"]) > 0:
            signals.append("legal-move dead ends observed")
        if int(r["no_novel_states"]) > 0:
            signals.append("fully duplicate successor sets observed")
        if not signals:
            signals.append("some progress observed")
        reason = {
            "state_limit": "expansion budget reached; solvability unknown",
            "time_limit": "time budget reached; solvability unknown",
            "exhausted": "reachable search frontier exhausted",
            "cancelled": "search cancelled; solvability unknown",
        }.get(r["status"], r["status"])
        output.append(dict(r, termination_explanation=reason, observations="; ".join(signals)))
    return output


def compare_decisions(traces):
    """Aggregate the first expansions by solver/profile and seed.

    Incoming moves describe which frontier nodes were expanded, not successive
    moves in a single game. Root is excluded from move-type counts.
    """
    groups = {}
    for row in traces:
        key = row["algorithm"], int(row["seed"])
        groups.setdefault(key, []).append(row)
    comparisons = []
    for (name, seed), steps in groups.items():
        steps.sort(key=lambda x: int(x["expansion"]))
        types = Counter()
        for step in steps:
            move = json.loads(step["move"])
            if move:
                types[move["type"]] += 1
        comparisons.append(dict(
            algorithm=name, seed=seed, recorded_expansions=len(steps),
            first_move=steps[1]["move"] if len(steps)>1 else "",
            mean_depth=mean(int(s["depth"]) for s in steps),
            max_foundations=max(int(s["foundations"]) for s in steps),
            min_hidden=min(int(s["hidden"]) for s in steps),
            incoming_move_counts=json.dumps(dict(types), sort_keys=True)))
    return comparisons


def analyze(directory):
    directory = Path(directory)
    runs = load_csv(directory / "runs.csv")
    traces = load_csv(directory / "search_traces.csv")
    if not runs:
        raise ValueError("No runs found")
    verify_best_paths(directory, runs)
    failures = failure_rows(runs)
    comparisons = compare_decisions(traces)
    write_csv(directory / "failures.csv", failures,
              list(runs[0]) + ["termination_explanation","observations"])
    write_csv(directory / "decision_comparison.csv", comparisons,
              ["algorithm","seed","recorded_expansions","first_move","mean_depth",
               "max_foundations","min_hidden","incoming_move_counts"])
    summary = []
    for name in dict.fromkeys(r["algorithm"] for r in runs):
        group = [r for r in runs if r["algorithm"] == name]
        unsolved = [r for r in group if not int(r["solved"])]
        reasons = Counter(r["status"] for r in unsolved)
        summary.append(dict(algorithm=name, attempts=len(group), unsuccessful=len(unsolved),
                            state_limit=reasons["state_limit"], time_limit=reasons["time_limit"],
                            exhausted=reasons["exhausted"], cancelled=reasons["cancelled"],
                            mean_max_foundations=mean(int(r["max_foundations"]) for r in group),
                            mean_hidden_reduction=mean(int(r["initial_hidden"])-int(r["min_hidden"]) for r in group),
                            mean_duplicates=mean(int(r["duplicates"]) for r in group),
                            mean_peak_frontier=mean(int(r["peak_frontier"]) for r in group),
                            mean_max_depth=mean(int(r["max_depth"]) for r in group)))
    write_csv(directory / "diagnostic_summary.csv", summary, list(summary[0]))
    return summary


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path)
    args = p.parse_args()
    analyze(args.directory)


if __name__ == "__main__":
    main()
