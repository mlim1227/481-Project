"""Compare scoring profiles and export bounded expansion traces on matched deals."""
import argparse
from dataclasses import asdict
import json
from math import isfinite
from pathlib import Path
import platform

from results.benchmark import FIELDS, diagnostic_row, summarize, verify_solution, write_csv
from solitaire.game import SolitaireGame
from solitaire.solvers import SOLVERS
from solitaire.solvers.heuristics import ASTAR_PROFILES, GREEDY_PROFILES, Weights
from solitaire.solvers.measurement import measure

PROFILES = {f"Greedy / {name}": ("Greedy", w) for name, w in GREEDY_PROFILES.items()}
PROFILES.update({f"A* / {name}": ("A*", w) for name, w in ASTAR_PROFILES.items()})
BASELINES = {"BFS": ("BFS", None), "DFS": ("DFS", None),
             "A*": ("A*", ASTAR_PROFILES["remaining+stock"]),
             "Greedy": ("Greedy", GREEDY_PROFILES["balanced"])}
TRACE_FIELDS = ["algorithm", "seed", "expansion", "depth", "move", "foundations", "hidden",
                "stock", "heuristic", "priority", "frontier", "legal_moves"]
RUN_FIELDS = FIELDS + ["solver", "remaining_weight", "hidden_weight", "stock_weight", "trace_rows"]


def experiment(seeds, profiles, max_states, time_limit, trace_limit, output_dir):
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    rows, traces, paths = [], [], []
    # Rotate solver order deterministically to reduce systematic order effects.
    names = list(profiles)
    for i, seed in enumerate(seeds):
        ordered = names[i % len(names):] + names[:i % len(names)]
        for label in ordered:
            algorithm, weights = profiles[label]
            initial = SolitaireGame(seed=seed).get_state()
            key = initial.get_key()
            measured = measure(SOLVERS[algorithm], initial, max_states=max_states,
                               time_limit=time_limit, weights=weights, trace_limit=trace_limit)
            r = measured.result
            if key != initial.get_key():
                raise ValueError("Solver mutated input")
            verify_solution(initial, r)
            row = dict(algorithm=label, seed=seed, status=r.status, solved=int(r.solved),
                       runtime_seconds=r.runtime_seconds, peak_memory_bytes=measured.peak_memory_bytes,
                       states_explored=r.states_explored, states_generated=r.states_generated,
                       solution_moves=len(r.moves) if r.solved else "",
                       max_states=max_states, time_limit_seconds=time_limit, **diagnostic_row(r),
                       solver=algorithm, remaining_weight=weights.remaining if weights else "",
                       hidden_weight=weights.hidden if weights else "",
                       stock_weight=weights.stock if weights else "", trace_rows=len(r.trace))
            rows.append(row)
            for t in r.trace:
                step = asdict(t)
                step["move"] = json.dumps(t.move, sort_keys=True)
                traces.append(dict(algorithm=label, seed=seed, **step))
            # Save a legal best-progress path even for an unsuccessful run, without
            # confusing it with a winning solution. Each record contains the full move dictionaries.
            paths.append(dict(algorithm=label, seed=seed, status=r.status,
                              moves=r.diagnostics.best_path))
            print(f"{label:24} seed={seed:3} {r.status:12} {r.states_explored:5} "
                  f"foundation={r.diagnostics.max_foundations:2}", flush=True)
    (output_dir / "best_paths.jsonl").write_text("".join(json.dumps(p)+"\n" for p in paths), encoding="utf-8")
    write_csv(output_dir / "runs.csv", rows, RUN_FIELDS)
    write_csv(output_dir / "search_traces.csv", traces, TRACE_FIELDS)
    summary = summarize(rows)
    write_csv(output_dir / "summary.csv", summary, list(summary[0]))
    metadata = dict(seeds=list(seeds), profiles={k: {"solver": a, "weights": asdict(w) if w else None}
                                                 for k,(a,w) in profiles.items()},
                    max_states=max_states, time_limit_seconds=time_limit, trace_limit=trace_limit,
                    python=platform.python_version(), platform=platform.platform(),
                    information="full", memory="peak traced Python allocations, includes trace collection",
                    runtime="wall time with tracing and diagnostics enabled",
                    traces="first N non-stale expansions per run, not a continuous playback path")
    (output_dir / "metadata.json").write_text(json.dumps(metadata, indent=2)+"\n", encoding="utf-8")
    return rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--mode", choices=["weights", "baseline"], default="weights")
    p.add_argument("--seed-start", type=int, default=100)
    p.add_argument("--seed-count", type=int, default=10)
    p.add_argument("--max-states", type=int, default=500)
    p.add_argument("--time-limit", type=float, default=3)
    p.add_argument("--trace-limit", type=int, default=50)
    p.add_argument("--output-dir", type=Path, required=True)
    p.add_argument("--greedy-weights", nargs=3, type=float, metavar=("REMAINING","HIDDEN","STOCK"),
                   help="Add a custom Greedy profile to the weight study.")
    p.add_argument("--astar-weights", nargs=3, type=float, metavar=("REMAINING","HIDDEN","STOCK"),
                   help="Add a custom admissible A* profile to the weight study.")
    args = p.parse_args()
    if (args.seed_count < 1 or args.max_states < 1 or args.trace_limit < 0 or
            not isfinite(args.time_limit) or args.time_limit <= 0):
        p.error("positive limits required (trace limit may be zero)")
    profiles = dict(PROFILES if args.mode == "weights" else BASELINES)
    for algorithm, values in [("Greedy", args.greedy_weights), ("A*", args.astar_weights)]:
        if values is None:
            continue
        if args.mode != "weights":
            p.error("Custom weights are only allowed in weights mode.")
        try:
            weights = Weights(*values)
        except ValueError as error:
            p.error(str(error))
        if algorithm == "A*" and not weights.admissible:
            p.error("A* custom weights must preserve admissibility.")
        profiles[f"{algorithm} / custom"] = (algorithm, weights)
    experiment(range(args.seed_start, args.seed_start+args.seed_count),
               profiles,
               args.max_states, args.time_limit, args.trace_limit, args.output_dir)


if __name__ == "__main__":
    main()
