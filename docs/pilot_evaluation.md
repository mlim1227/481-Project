# Pilot evaluation — reference algorithms

The bundled benchmark ran on five full, seeded random deals (seeds 0–4).
Every algorithm received the same five starting boards, with 5,000 explored
states and a 5-second wall-time limit per run. The run produced 20 recorded
attempts, and all four reported wins were independently replayed to a winning
board by the runner. Full-information search was used.

| Algorithm | Wins | Win rate | Mean runtime (s) | Mean peak memory (MiB) | Mean states explored |
| --- | ---: | ---: | ---: | ---: | ---: |
| BFS | 0/5 | 0% | 4.799 | 61.60 | 4,659 |
| DFS | 4/5 | 80% | 3.637 | 74.51 | 1,294 |
| A* | 0/5 | 0% | 4.880 | 104.89 | 4,193 |
| Greedy | 0/5 | 0% | 5.005 | 66.96 | 2,948.4 |

DFS solved four deals; its mean winning solution length was 728 moves.
The other methods reached either the state budget or time budget. This
does not establish that DFS is universally superior, or that remaining
deals are unsolvable. The sample is small, and the DFS ordering is a
particular deterministic implementation choice. BFS and A* prioritize
short solutions when allowed to complete; DFS may find long solutions.

## Metrics
- Runtime: elapsed wall-clock seconds inside search, measured with
  `perf_counter`, with allocation tracking enabled. Allocation tracking
  adds overhead, and other development validation took place during the
  pilot; repeat the final experiment on an otherwise idle machine.
- Memory: peak Python allocations traced with `tracemalloc`, not total
  process RSS. GUI readings can also include concurrent drawing allocations.
- States explored: non-stale states removed from the frontier and examined;
  includes the goal when found. Generated-state count is also retained.
- Win rate: verified wins / all attempts, including time and state limits.
- Solution length: number of moves; averaged only over successful runs.

Raw results, summary, limits and platform metadata are in `results/`.
The four PNGs are generated from the actual CSV. For a final academic report,
coordinate the algorithm implementations with your teammates, select a
larger seed set in advance and use equal search budgets. Run again on a
consistent machine and report the exact environment and methodology.
