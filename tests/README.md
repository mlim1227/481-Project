# Tests

Run `python -m pytest -q` from the project root. Includes the 59 original
card/game/state/rule tests, plus solver, benchmark, plotting and headless
Pygame integration tests. The near-win fixtures verify legal solution replay,
not the solve rate of randomly dealt games. The benchmark uses separate
full seeded deals.

The research extension adds test_heuristics.py and test_failure_analysis.py,
covering weight validation, admissibility on known near-win states, bounded
traces, cycle diagnostics, best-progress path replay, repeatable exports and
plots. Tests do not imply optimal heuristic weights on random deals.
