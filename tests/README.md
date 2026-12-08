# Tests

From the repository root, run:

```sh
python -m pytest -q
```

The suite covers cards, initial dealing, game state copying, legal moves,
controller consistency, DFS, BFS, A*, and Greedy search. Solver tests include
known wins, search limits, cycle termination, and solution replay.
Two strict expected failures document the existing A* failure-reason issue;
see `docs/role1_notes.md` for details.
