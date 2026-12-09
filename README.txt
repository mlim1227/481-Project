SOLITAIRE SOLVER — SETUP AND RUN INSTRUCTIONS
============================================

Requirements: Python 3.11+ (tested on Linux Python 3.12.16), pip, graphical desktop for manual play.

1. Extract the ZIP and open a terminal inside Solitaire-Solver.
2. Create a virtual environment:
   Windows: py -3 -m venv .venv
   macOS/Linux: python3 -m venv .venv
3. Activate:
   Windows PowerShell: .\.venv\Scripts\Activate.ps1
   macOS/Linux: source .venv/bin/activate
4. Install:
   python -m pip install -r requirements.txt
5. Start:
   python main.py
6. Run tests:
   python -m pytest -q
7. Run the pilot and generate graphs:
   python -m results.benchmark --seeds 0 1 2 3 4 --max-states 5000 --time-limit 5
   python -m results.plot_results

Current implementation: playable manual interface, BFS/DFS/A*/Greedy reference
solvers, solver controls and playback, measured comparisons and tests.
No credentials required. See README.md for details and limitations.

HEURISTIC RESEARCH
Additional experiments and diagnostics are documented in README.md.
The supplied results/weight_study and results/expanded_study directories
include actual measurements, decision traces, and seven graphs each.
Use a new output directory when experimenting with different settings.
