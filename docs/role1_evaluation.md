# Role 1 - Game engine, DFS and correctness evaluation

Michael Lim | CPSC 481 | Klondike Solitaire

## Scope and implementation

The existing shared engine was retained. This update adds DFS-only diagnostic
counters and a bounded trace, targeted engine and solver validation, and a
controlled DFS experiment. It does not change BFS, A*, Greedy, the GUI, or
`results/benchmark.py` (the team-wide benchmark placeholder).

The solver models complete-information, draw-one Klondike: seven tableau
columns (28 cards, 21 hidden initially), a stock (24 cards), a waste and four
suit-specific foundations. It uses unlimited stock recycling and permits legal
foundation-to-tableau moves. The solver stores the exact order and visibility
of every card, including face-down cards. It is a single-agent, discrete,
sequential, deterministic planning problem once the deal is fixed; the rules
are known and the state is fully observable to the solver, unlike human play.

| Search concept | Implementation |
|---|---|
| Initial state | Seeded shuffle and deal (`SolitaireGame`) |
| State | Ordered stock, waste, seven tableau columns, four foundations |
| Actions | Seven move types returned by `get_legal_moves` |
| Transition | `apply_move` independently copies and updates the board |
| Goal | All 52 cards in foundations (assuming a valid board) |
| Cost | One per action, including draw and recycle |
| State identity | Nested tuples of suit, rank and face-up flag, in pile order |

```mermaid
flowchart TD
    D[Seeded Deck] --> G[SolitaireGame]
    G --> S[GameState]
    S --> Q[DFS LIFO stack]
    Q --> R[get_legal_moves]
    R --> O[Optional sibling ordering]
    O --> T[apply_move: independent successor]
    T --> K[get_key: state identity]
    K --> P{New state or shallower path?}
    P -->|Yes| Q
    P -->|No| X[Skip duplicate]
    Q --> W[Goal / budget check]
    W --> V[Solution and diagnostic metrics]
```

## DFS ordering and cycle detection

Both variants use a LIFO stack, a best-depth dictionary and a parent map.
Plain DFS uses the generator's move order; ordered DFS sorts the same legal
moves by the following priorities (smaller is explored first). Reversing the
push order makes the preferred move the next stack pop. This is heuristic
sibling ordering, not greedy best-first search or minimax. No moves are removed
by the ordering. A previously discovered state is skipped if the new depth is
not smaller; a shallower path can reopen the state. The algorithm is not
optimal. Bounds may prevent it from finding an existing solution. The graph
search dictionaries can grow with the discovered state space.

| Priority | Move |
|---:|---|
| 0 | Tableau or waste to foundation |
| 1 | Tableau sequence move revealing a hidden card |
| 2 | Waste to tableau |
| 3 | Draw or recycle stock |
| 4 | Other tableau sequence moves |
| 5 | Foundation to tableau |

### Actual seed-42 root expansion

Column labels below are one-based for readability. Source code uses zero-based
indices. The trace records the actual successors and their push outcomes; the
first two expanded states are shown, with no claim about unvisited branches.

```mermaid
flowchart TD
    A[Initial seed 42: visit 1] --> B[3 diamonds: column 3 to 7, priority 1]
    A --> C[Draw stock, priority 3]
    A --> D[2 spades: column 1 to 3, priority 4]
    B --> E[Sequence starting 4 spades: column 7 to 3, priority 1]
    B --> F[Draw stock, priority 3]
    B --> G[2 spades: column 1 to 7, priority 4]
    classDef preferred fill:#dbeafe,stroke:#2563eb,color:#111827
    class B,E preferred
```

The first move places the 3 of Diamonds on the 4 of Spades and reveals a
previously hidden card. The next move transfers the face-up sequence starting
with the 4 of Spades from column 7 to column 3, revealing another card. The
other successors remain available for backtracking. See `seed42_trace.json`
for the recorded first five expansions.

## Controlled evaluation: 50 paired deals

Run from the repository root:

```sh
python -m pytest -q
python -m results.role1_dfs_study --deals 50 --max-states 1000 --max-depth 300
```

Seeds 0 through 49; 50 deals per variant (100 runs total); same 1,000 explored
state and 300-depth limits; both variants use the same engine and duplicate
handling. Execution order alternates across seeds. Runtime is the solver's
wall-clock duration, excluding replay validation and CSV writing. One timed
run per seed and variant, Python 3.13.5 on Linux x86-64 in a hosted environment.
Every claimed win was independently replayed, checking legal actions,
52 unique cards, visibility, tableau and foundation order, and the win state.

| Metric | Plain DFS | Ordered DFS |
|---|---:|---:|
| Solved deals | 0 / 50 | 23 / 50 |
| Solve rate | 0% | 46% |
| Mean states explored | 1000.00 | 623.18 |
| Mean states generated | 3290.80 | 3228.40 |
| Mean runtime | 226.74 ms | 237.97 ms |
| Median runtime | 220.71 ms | 248.93 ms |
| Pooled branching factor | 4.24 | 6.60 |
| Duplicate successors skipped | 81,436 | 80,155 |
| Duplicate rejection rate | 49.49% | 49.66% |
| Mean peak frontier entries | 683.62 | 1023.26 |
| Mean maximum depth reached | 299.70 | 196.82 |
| Mean best foundation count | 5.56 | 30.54 |
| Mean solution length (wins only) | N/A | 152.91 |

Ordered DFS improved the solve rate by 46 percentage points and reduced mean
explored states by 37.68%, but increased mean runtime by roughly 5% and mean
peak frontier size by roughly 50%. It encountered more branching per expanded
node, so visiting fewer states did not imply less successor work. Both versions
rejected roughly half of evaluated successors as equal-or-deeper duplicates;
this does not measure the causal speedup from duplicate detection because both
variants retain it. The measured branching factor is search-dependent, not a
fixed property of all Solitaire positions. Peak frontier is a count, not bytes
of memory; the explored and parent maps also consume memory.

For seed 42: plain DFS hit the budget at 1,000 explored states; ordered DFS
solved in 147 explored states and 146 legal moves. The successful solution was
replayed to a verified win. The 27 remaining ordered runs and all 50 plain runs
hit the explored-state limit; none is established to be unwinnable. The study
is not a measurement of the true winnability of Solitaire or an optimality
claim, and does not compare BFS, A*, or Greedy on all 50 deals.

## Diagnostic definitions

- `states_explored`: non-stale popped states processed, including a goal and
  depth-boundary nodes; already-won input returns zero by existing convention.
- `expanded_nodes`: nodes whose successors were actually generated (including
  dead ends, excluding goal and depth-boundary nodes).
- `states_generated`: successor transitions evaluated, including duplicates;
  excludes the root. `states_enqueued`: root plus accepted successors.
- `duplicates_skipped`: generated successors reached previously at equal or
  shallower depth. `reopened_states`: accepted improvements to a known depth.
- `stale_entries_skipped`: outdated stack entries ignored when popped.
- `mean_branching_factor`: generated / expanded; pooled in summary across runs.
- `peak_frontier`: largest number of stack entries (including stale entries).
- `max_depth_reached`: largest depth of a processed stack entry.
- `best_foundation_count`: highest number of foundation cards in processed
  states, not necessarily the terminal state's count.
- `trace_limit`: optional number of expansion records, disabled by default.

## Validation

The supplied snapshot passed 106 tests. The update adds 18 parameterized test
cases for a total of 124 passing tests. Ten deterministic random walks test
all generated successors at up to 30 sampled positions per deal against board
invariants and input immutability. Further tests verify counters, cycle
rejection and trace transparency. All four solvers also solve and replay a
reachable three-move endgame from seed 42. Existing tests cover solved boards,
one- and two-move wins, invalid moves, stock cycles, and full seed-42 DFS and
Greedy replay. These are targeted regression checks, not exhaustive verification
of every possible board or of move-generator completeness. No manual GUI test
was performed in this update.

## Slide-ready portion (approximately 4-5 minutes)

### Slide 1: Game engine and state representation
- Complete-information draw-one Klondike, 52 cards / seven tableau columns.
- State includes every card's identity, order and visibility.
- Seven legal action types; independent successors; unit action cost.
- Shared engine used by all four solvers.

Speaker notes: My responsibility was the game engine and DFS. I represented
the board as four kinds of piles, retaining hidden card identities for the
search model. The solver calls the same legal move generator as the other
search methods and creates a new state for each action. A solution is a path
from a seeded deal to a board with all 52 cards in the foundations. This is a
complete-information model, so our results should not be interpreted as those
of an AI that can see only the cards a human can see.

### Slide 2: DFS and domain-specific search ordering
- LIFO frontier; depth-limited graph search.
- Exact-state key and shallowest-depth dictionary prevent redundant search.
- Prioritize foundations and newly revealed cards; keep all legal alternatives.
- Show seed-42 trace diagram above.

Speaker notes: DFS explores a branch deeply before it backtracks. The order
of the children is important because there are many reversible actions in
Solitaire. I compare plain DFS against the same DFS with domain-specific move
ordering. For instance, in seed 42 the solver initially prefers moving the
three of diamonds to tableau column seven because it exposes a hidden
card. Stock draws and other rearrangements remain on the frontier. If a
successor is already known at an equal or shallower depth, it is skipped.
A shorter route to a known state can still be considered. Unlike alpha-beta
pruning, this does not assume an opponent or alternating max and min turns.

### Slide 3: Experimental evaluation
- 50 identical seeds per variant; 1,000-state and 300-depth limits.
- Plain DFS: 0/50 wins; ordered DFS: 23/50 wins (46%).
- Mean explored states: 1000 vs 623; mean runtime: 227 vs 238 ms.
- Roughly half of successor transitions rejected as duplicates in both variants.

Speaker notes: I evaluated the impact of ordering independently from duplicate
handling. Both configurations received the same deals and limits. The ordered
variant solved 23 of the 50 games, whereas plain DFS hit the state budget on
every game. The mean number of explored states decreased by about 38 percent.
However, runtime did not decrease overall, and the ordered variant's frontier
was larger. This shows that node count, branching and runtime measure different
aspects of performance. The results demonstrate improved success under this
specific budget, not a guarantee of finding every possible solution.

### Slide 4: Correctness, limitations and conclusion
- 124 tests passed; 18 new targeted cases.
- Every successful benchmark path replayed and checked against board invariants.
- All four solvers validated on a reachable three-move endgame.
- Search-budget failures are not proof that a deal is unwinnable.

Speaker notes: Since every solver depends on the shared engine, I also tested
whether generated moves preserve the game rules. The new tests check that
cards are not lost or duplicated, legal pile ordering is retained, and the
original board is not modified by simulated actions. Every successful DFS
benchmark was replayed to a valid win, and all four algorithms solved a
reachable three-move endgame. The experiment establishes that move ordering
is useful for our DFS implementation under a limited search budget, while
leaving open the question of how to improve memory use and performance at
larger budgets. Future work could compare symmetry reduction or other pruning
strategies, but those are not implemented here.
