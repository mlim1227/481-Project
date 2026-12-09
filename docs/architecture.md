# Implemented architecture

```mermaid
flowchart TD
    M[main.py] --> GUI[gui.py]
    GUI --> G[game.py]
    GUI --> A[Solver registry]
    G --> S[state.py]
    G --> C[cards.py]
    A --> E[common.py search]
    E --> R[rules.py]
    R --> S
    S --> C
    B[benchmark.py] --> A
    GUI --> P[measurement.py]
    B --> P
    P --> A
    B --> CSV[CSV and metadata]
    CSV --> Plot[plot_results.py]
```

Manual moves and AI moves use the same game rules. A solver searches copied
states, returns a sequence of move dictionaries, and never touches the live
board. The GUI runs search in a separate thread, collects the result via a
queue, and replays moves through the game rules. The benchmark verifies all
reported solutions independently before recording a win.

## Research instrumentation

```mermaid
flowchart TD
    H[heuristics.py] --> E[common.py]
    E --> D[Diagnostics and traces]
    X[heuristic_experiment.py] --> E
    D --> CSV[Runs and traces CSV]
    D --> P[Best paths JSONL]
    CSV --> F[failure_analysis.py]
    P --> F
    F --> G[plot_analysis.py]
```

The research runner rotates algorithm order by seed and uses the same
initial deal and limits for all profiles in each study. Best-progress
paths and solutions are checked against the original game engine.
