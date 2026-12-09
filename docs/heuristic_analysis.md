# Heuristic experiment and unsuccessful-game analysis

## Setup

The research extension ran 270 measured attempts, separate from the earlier
20-run historical pilot. All runs used full-information draw-one Klondike,
unit move cost, the original game rules, matching starting deals and equal
limits within a study. The runner rotates profile order by seed. Runtime
is elapsed wall time with Python allocation tracing and diagnostics enabled;
memory is peak traced Python allocations, not total process RSS. The
development machine was also performing validation work; repeat larger-budget
experiments on an idle machine for final report timing.

- Weight study: 10 deals (seeds 100–109), seven profiles, 500 expanded
  states and three seconds per attempt, first 75 expansions retained.
- Expanded study: 50 deals (seeds 0–49), four reference algorithms using
  default profiles, 300 expanded states and three seconds per attempt,
  first 50 expansions retained.
- These are exploration-budget-limited studies, not a representative estimate
  of unlimited solver success. The earlier pilot used different budgets
  and pre-diagnostics code; do not pool it with these studies.

## Alternative heuristic weights

The score is R*r + H*h + S*s, where r is remaining foundation moves,
h is hidden tableau cards, and s is stock size. Lower scores are preferred.
Greedy searches by this score; A* adds unit-cost path depth. A* restricts
weights to R and S in [0,1], H=0 (nonzero combined). Every non-foundation
card requires a foundation move, and current stock cards also require
separate draws. Hidden-card exposure can overlap with those moves, so it
is not added to the admissible estimate. This restriction preserves the
lower bound; Greedy profiles make no optimality claim.

| Profile | R,H,S | Wins | Mean max foundations | Mean net hidden reduction |
| --- | --- | ---: | ---: | ---: |
| Greedy balanced | 4,3,1 | 0/10 | 11.2 | 11.0 |
| Greedy foundation | 8,3,1 | 0/10 | 14.9 | 13.6 |
| Greedy hidden | 4,8,1 | 0/10 | 13.5 | 12.7 |
| Greedy stock | 4,3,5 | 0/10 | 2.8 | 6.9 |
| Greedy equal | 1,1,1 | 0/10 | 2.8 | 6.9 |
| A* remaining + stock | 1,0,1 | 0/10 | 5.5 | 2.5 |
| A* remaining only | 1,0,0 | 0/10 | 2.3 | 4.6 |

All 70 attempts reached the state limit. The foundation profile made the
most progress on these particular deals, averaging 3.7 more cards in
foundations than the balanced profile. It also used more traced memory
(17.38 vs 13.27 MiB). This suggests a candidate for further study, not
a proven best weight set or a higher win rate. The GUI defaults have not
been changed based on this small exploratory sample.

## Expanded baseline study

| Algorithm | Wins | Win rate | Mean runtime s | Mean peak MiB | Mean expanded | Mean max foundations |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| BFS | 0/50 | 0% | 0.239 | 3.96 | 300 | 2.32 |
| DFS | 1/50 | 2% | 0.591 | 15.15 | 298.74 | 14.04 |
| A* | 0/50 | 0% | 0.302 | 9.37 | 300 | 4.62 |
| Greedy | 0/50 | 0% | 0.323 | 6.44 | 300 | 7.62 |

DFS's verified winning path contained 236 moves. Every other attempt hit
the state limit, including all 70 weight-study attempts. In all there are
269 unsuccessful-run records. A state limit does not prove a deal is
unsolvable. BFS and A* prioritize short solutions, so these very tight
budgets can favor DFS progress; no general superiority is established.

## Comparing decisions: matched seed 0

The first 50 expansions of the four algorithms (see decision_comparison.csv):

| Algorithm | First non-root incoming move | Mean depth | Max foundations | Min hidden |
| --- | --- | ---: | ---: | ---: |
| BFS | draw_stock | 5.70 | 2 | 17 |
| DFS | tableau_to_foundation, source 1 | 24.50 | 7 | 15 |
| A* | draw_stock | 16.10 | 2 | 20 |
| Greedy | tableau_to_foundation, source 1 | 22.58 | 7 | 14 |

BFS spread expansions across shallow alternatives. DFS explored much deeper
paths and Greedy preferred visible foundation progress. A* can favor
stock draws because the score includes the necessary remaining draws.
These observations explain ordering differences, not causal proof of
why any particular run failed. Each trace row records the move from its
own parent; adjacent rows are not necessarily successive game moves.

## Diagnostic definitions and limitations

- Max depth, maximum foundations, minimum hidden tableau cards and best
  heuristic are extrema of examined (expanded) nodes, except initial
  board progress is included even if cancelled before examination.
- Hidden reduction is initial hidden count minus minimum observed hidden
  count, not a cumulative number of reveal actions.
- Duplicate successors are rejected repeat states. Improved-depth
  re-admissions and stale heap removals are separate A* counters.
- Peak frontier counts all queued/stacked/heap entries including stale entries.
- Dead ends have zero legal moves (excluding goals); fully duplicate
  successor sets have legal moves but no novel accepted state.
- Best paths use lexicographic progress: most foundation cards, then
  fewest hidden tableau cards, then fewest stock cards. They are legal
  paths to one observed state, not solutions unless that state is won.
  Every exported path is replayed and checked independently. Maximum
  foundations and minimum hidden may come from different expanded states.
- Traces are bounded; no claim is made that unrecorded decisions are
  observable. Foundation count and other progress measures are proxies,
  not necessarily correlated with solvability or solution length.

For a final evaluation, preselect more generous common budgets, reserve
fresh seeds for validating promising heuristic profiles, run on an idle
machine, and report wins alongside cost and incomplete-run counts.
