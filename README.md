# Solitaire Solver — CPSC 481

A playable Python/Pygame Klondike Solitaire game with BFS, DFS, A*, and Greedy Best-First Search reference implementations, a shared solver interface, automated tests, and reproducible experiments.

This development copy builds on the original team's game and preserves the existing card, game, state and rules modules. It is not merged into the team's repository. The algorithms are reference implementations ready for review or replacement by teammates.

## Quick start

From this project directory:

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows PowerShell: .\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

The existing manual game is on the left, with the AI controls on the right.
- Select BFS, DFS, A*, or Greedy, then click **Solve**.
- **Stop** cancels the search or discards remaining playback moves.
- **Next move** applies one legal move; **Auto play** plays the solution automatically and can be paused.
- The result panel displays elapsed search time, peak traced Python memory, explored/generated states and solution length.
- A manual board click clears any pending solution. Manual board changes are blocked during search or autoplay. Restart (or R) creates a new deal; during a search it first requests cancellation. Esc stops the solver.
- A successful solver run does not change the board until moves are played.

## Testing

```bash
python -m pytest -q
```

The 59 original tests and 75 added tests passed (134 total) in the development environment, Python 3.12.16 on Linux with pygame 2.6.1 and pytest 9.2.0. GUI tests use the dummy SDL display and test actual controls and game-state changes.

## Reproduce the pilot experiment

```bash
python -m results.benchmark --seeds 0 1 2 3 4 --max-states 5000 --time-limit 5
python -m results.plot_results
```

To run a larger experiment with the same limits per algorithm (choose different limits if agreed with your team):

```bash
python -m results.benchmark --seeds 0 1 2 3 4 5 6 7 8 9 --max-states 10000 --time-limit 15 --output results/final_results.csv
python -m results.plot_results --input results/final_results.csv --output-dir results/final_graphs
```

The runner saves raw CSV, summary CSV and metadata JSON. The graph script produces four PNGs. Results are limit-dependent; a failure to solve within a budget is not proof a deal is unsolvable.

## Folder guide

| Path | Purpose |
| --- | --- |
| `main.py` | Launch the game |
| `solitaire/cards.py`, `game.py`, `state.py`, `rules.py` | Original game logic |
| `solitaire/gui.py` | Manual interface and solver controls |
| `solitaire/solvers/` | Search implementations, shared contract and metrics |
| `tests/` | Core, solver, benchmark and GUI tests |
| `results/` | Experiment runner, pilot data and graphs |
| `docs/` | Architecture, integration contract and evaluation notes |
| `assets/cards/` | Optional artwork; current cards are drawn with pygame |

## Important design choices

- All algorithms use the same complete-information game state (including hidden card identities); they may still only make legal moves. This is an experimental choice to review with the team; it is not a claim to model a human player's information.
- Each move, including a draw or recycle, costs one.
- BFS uses FIFO; DFS uses LIFO with a deterministic move order; A* uses a lower bound on remaining foundation moves and stock draws; Greedy uses a progress heuristic.
- Search limits, cycle detection, and cooperative cancellation prevent unbounded searches in normal use.
- The original uploaded files remain unchanged. Review this copy in a separate Git branch and coordinate with teammates before merging.

See [integration contract](docs/solver_integration.md) and [evaluation notes](docs/pilot_evaluation.md).

## Heuristic research extension

The project now supports five preset Greedy weight configurations and two
admissible A* heuristics. The default GUI behavior is unchanged. Run the
research scripts from the folder containing `main.py` and `requirements.txt`.

### Weight experiment (70 runs)

```bash
python -m results.heuristic_experiment --mode weights --seed-start 100 --seed-count 10 --max-states 500 --time-limit 3 --trace-limit 75 --output-dir results/weight_study
python -m results.plot_analysis results/weight_study
```

To include your own Greedy weights, append `--greedy-weights 6 2 1` to the
experiment command (use a new output directory to preserve the supplied data).
Admissible A* weights can be specified using `--astar-weights 1 0 0.5`.
Order: remaining, hidden, stock. A* rejects any weights that exceed the
proven lower bound.

### Expanded matched-deal experiment (200 runs)

```bash
python -m results.heuristic_experiment --mode baseline --seed-start 0 --seed-count 50 --max-states 300 --time-limit 3 --trace-limit 50 --output-dir results/expanded_study
python -m results.plot_analysis results/expanded_study
```

The smaller state budgets in these studies permit comparing a larger
predefined seed set; they are intentionally not the same as the earlier
five-deal pilot budget. To run a longer experiment, change both limits and
choose a different output directory. Do not combine results from different
budgets as if they were a single experiment. The initial five-deal pilot
is retained as historical data from the pre-diagnostics version.

Every study directory contains raw runs, aggregate metrics, metadata,
bounded expansion traces, legal best-progress paths, failure observations,
decision comparisons and seven PNG charts. See
[heuristic research notes](docs/heuristic_analysis.md) for interpretation.
