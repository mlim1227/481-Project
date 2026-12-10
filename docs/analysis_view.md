# AI Search Inspector

Optional alternate view for the existing Solitaire GUI. The normal board and all
previous controls remain available; no heuristic weights, search ordering, game
rules, or seed behavior have been changed.

## How to use

1. Run `python main.py` as usual. Start a human game (seed 42 is a useful demo).
2. Click **ANALYSIS VIEW** in the bottom right (or press A). The window widens
   from 900 x 760 to 1320 x 760. **NORMAL VIEW** restores the original width.
3. **Solution / board** lists legal moves on the actual board, with the active
   algorithm's scores. During solution playback, the next planned move is
   highlighted. The existing pause, step and speed buttons still work.
4. To observe a search from its first expansion, select **Live search** before
   clicking a solver button. Select **Pause** before launching if you want to
   inspect each expansion manually. Space toggles pause; Right steps once.
5. **Candidate moves** shows the last expanded board's legal successors, scores,
   and actual outcomes (queued, duplicate, reopened where reported, depth cutoff).
   **Pending frontier** lists every pending queue/stack entry in pop order, eight
   per page. Click an entry to pause and preview that pending board. Some entries
   can be stale and skipped by the algorithm later.
6. Switch to **Solution / board** or close the inspector to stop throttling the
   search. The actual board is never replaced by a simulated preview. Once a
   search finishes while in live mode, switch back and press Play or Step to
   replay its winning solution.

## Interpretation

- DFS: domain-specific sibling priority (smaller is preferred); the frontier
  itself is a LIFO stack, not a global priority queue.
- BFS: successor depth and FIFO order; no heuristic score.
- A*: f = g + h, where g is the number of moves from this search's starting
  board and h is the remaining foundation-card count.
- Greedy: h = 10*remaining + 3*hidden - 0.25*visible tableau cards.
- Candidate scores do not prove which move wins. The next planned solution move
  may differ from the most locally promising move. Live candidate rows show
  generation order (DFS shows intended sibling visit order), while the frontier
  tab shows actual pending pop order.
- "No new successors" means none were accepted during that expansion, not proof
  that the initial deal is unwinnable. A branch switch means the next expansion
  was not an accepted immediate successor of the previous observed expansion.
  This is a backtrack for DFS, and a frontier switch for other solvers.
- The inspector shows actual live expansions, not a complete historical replay
  or a proof of which branches are unwinnable. Opening it mid-search cannot
  reconstruct earlier expansions. Its duplicate count covers observed visits.
- Live mode intentionally delays the worker and copies the pending frontier for
  inspection. It adds overhead; do not compare its runtime to normal benchmarks.
  Close the inspector or select Solution / board for normal-speed search.

## Validation

`python -m pytest -q` — 138 passing tests in the supplied repo plus both previous
patches. Tests cover score parity, frontier ordering, duplicate and cutoff
observations, branch switching, pause/step/cancel behavior, successful solution
parity and non-destructive board previews. Pygame is unavailable in the test
environment: rendering calls were tested with mocks, not a real display.
