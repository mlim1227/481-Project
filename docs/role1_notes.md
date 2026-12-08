# Role 1: shared game engine and DFS

## Game model

The existing `Card`, `Deck`, `SolitaireGame`, and `GameState` represent a
standard 52-card, draw-one Klondike game with seven tableau columns, stock,
waste and four suit-specific foundations. The existing solver rules permit
unlimited recycling of the waste once the stock is empty, and allow foundation
cards to return to the tableau when legal. Each move has unit cost. The full
ordered deck is known to the solver (including hidden cards), so this is a
complete-information planning model rather than a human-observation-only agent.

- `get_legal_moves(state)` lists actions; `apply_move(state, move)` returns an
  independent successor without changing the input.
- `GameState.get_key()` includes card order and visibility in all piles.
- `GameState.is_won()` checks whether 52 cards are in the foundations, assuming
  a valid game state. Replay tests independently check valid foundations.
- Card and Deck types are now re-exported from the package rather than duplicated.
- Tableau placement requires both cards to be face up; foundation placement
  requires a face-up source. Human and solver stock recycling now agree.

## DFS

DFS uses a LIFO stack and records the shallowest discovered depth for each state.
A state reached by a shorter path can be reconsidered; stale stack entries are
skipped. The parent map reconstructs the move sequence. The stack remains LIFO
with either of the following configurations:

```python
from solitaire.game import SolitaireGame
from solitaire.solvers.dfs import solve

state = SolitaireGame(seed=42).state
ordered = solve(state, max_states=1000, max_depth=300)
plain = solve(state, max_states=1000, max_depth=300, prioritize_moves=False)
```

The default is DFS with domain-specific sibling ordering, not pure uninformed
DFS. It explores foundation moves, tableau moves that uncover hidden cards,
waste-to-tableau moves, stock actions, other tableau moves, then foundation
backtracking. No legal alternatives are pruned by the ordering. Use
`prioritize_moves=False` if comparing strictly uninformed DFS with BFS, A*, or
Greedy. Both variants are non-optimal and can fail under search budgets.
The explored-depth and parent dictionaries can grow with the number of distinct
states, so graph DFS here does not have the linear-space guarantee of tree DFS.

The result reason distinguishes `max_states`, `max_depth`, and
`frontier_exhausted`. `max_depth` is conservative: at least one explored state
at the depth boundary had legal moves; it does not establish that a solution
exists beyond the boundary. The default limits remain 50,000 explored states
and 300 moves; pass `max_depth=None` to disable the depth bound.

## Preliminary comparison

Same deal (seed 42), maximum 1,000 explored states and depth 300:

| Solver | Solved | Explored states | Solution moves |
| --- | --- | ---: | ---: |
| Plain DFS | No | 1000 | — |
| Ordered DFS | Yes | 147 | 146 |
| BFS | No | 1000 | — |
| A* | No | 1000 | — |
| Greedy | Yes | 231 | 127 |

Ordered DFS also solved seed 1 within 152 explored states (151 moves); neither
DFS variant solved seed 7 within the same 1,000-state budget. These are limited
checks, not a general performance ranking or evidence of optimality.

## Tests and follow-up

Run `python -m pytest -q` from the repository root. Tests cover rule rejection,
card and state identity, copying, recycling order, known one- and two-move wins,
limits, stock cycles, and legal solution replay. The seed-42 DFS and Greedy
solutions are replayed move by move, checking card conservation, pile ordering,
visibility, and a valid winning state. The GUI has not been manually tested.

A* currently hard-codes `"reason": "Not Solved"` in its final return, ignoring
the local `reason` variable. Two strict expected-failure tests record the issue;
its search implementation was not changed. Suggested fix for the A* owner:
replace the hard-coded value with `reason`, then remove the xfail decorator and
run the tests. BFS and Greedy also currently do not distinguish depth cutoffs
from frontier exhaustion. These are follow-up items, not changes in this patch.
