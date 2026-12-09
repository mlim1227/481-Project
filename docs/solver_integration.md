# Shared solver contract (team integration)

The public solver registry is in `solitaire/solvers/__init__.py`.
The four existing reference algorithms can be reviewed, modified or replaced
without rewriting the interface, tests or benchmarking code.

Each algorithm module exports:

```python
def solve(state, *, max_states=5000, time_limit=10.0, cancelled=None):
    ...
```

Return a `SolverResult` from `solitaire.solvers.common`:

| Field | Meaning |
| --- | --- |
| status | solved, exhausted, state_limit, time_limit, cancelled |
| moves | List of legal move dictionaries in execution order if solved; empty otherwise |
| states_explored | Count of non-stale frontier entries examined (goal included) |
| states_generated | Accepted frontier entries, including the root |
| runtime_seconds | Solver elapsed wall-clock seconds |
| solved | Derived property, true only when status is solved |

The solver must respect both resource limits and call the cancellation
callback regularly. Do not mutate the input game state. Use
`get_legal_moves(state)`, `apply_move(state, move)`, `state.get_key()`,
and `state.is_won()` from the existing game. Draw/recycle each cost one.
The allowed moves include returning foundation cards to the tableau.

A* uses a min-heap on g+h with an admissible heuristic: the number of cards
not on foundations plus the number in the stock. Each stock card requires
a separate draw before it can reach a foundation, and every remaining card
requires a foundation move. Cheaper paths to already-seen states are allowed.
BFS is FIFO with duplicate suppression. DFS is LIFO with duplicate suppression
and deterministic foundation/tableau/draw/reverse prioritization. Greedy uses
an intentionally non-admissible progress estimate that rewards foundation
progress and exposed cards. DFS and Greedy do not promise shortest solutions.

Required checks before merging a teammate's implementation:
1. Run all tests and ensure they pass.
2. Verify that returned solutions replay legally and win.
3. Verify cancellation and both limits.
4. Use the same seeds and limits for all algorithms.
5. Regenerate the CSVs and graphs; do not reuse reference results as if they
   measured different code.

## Research extension

All reference solvers also accept `weights=None` and `trace_limit=0`.
Weights are instances of `Weights` from `solitaire.solvers.heuristics`;
BFS/DFS reject non-None weights. Informed solvers retain their previous
defaults. A* rejects configurations outside the admissible family
(remaining and stock coefficients in [0,1], hidden coefficient 0).

`SolverResult.diagnostics` records the maximum depth, rejected duplicate
successors, improved-depth duplicate admissions, stale heap pops, peak
frontier entries, maximum foundations, minimum hidden tableau cards, lowest
observed heuristic, legal-move dead ends, fully duplicate successor sets,
and the legal path to the best-progress expanded node. Progress paths are
separate from winning moves (which remain empty when unsolved).

`SolverResult.trace` optionally retains the first N expanded nodes. Incoming
moves describe the edge from each node's own parent, not a continuous game
trajectory. BFS priority is depth, DFS priority is represented by the
stack order (blank numeric priority), and informed solvers report their
heuristic and primary priority. Trace collection is disabled by default
in the GUI and included in research benchmark timing and traced memory.
