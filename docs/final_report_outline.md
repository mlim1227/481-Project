# Final report outline

1. Title and team members (fill in team names and contributions).
2. Problem statement: full-information, draw-one Klondike search with unit move cost.
3. Approach: BFS, DFS, admissible A*, Greedy Best-First Search; state copying, cycle detection, limits, move order and scoring weights.
4. Software description: use architecture.md, GUI screenshot and solver interface.
5. Evaluation methodology: matched seeded deals; search budgets; runtime with allocation tracing; peak traced Python memory, win rate, expanded states and progress diagnostics.
6. Results and discussion:
   - Historical five-deal pilot (pre-diagnostics): pilot_evaluation.md.
   - Seven-profile weight study: results/weight_study/summary.csv and diagnostic_summary.csv.
   - Fifty-deal baseline study: results/expanded_study/summary.csv and diagnostic_summary.csv.
   - Explain late/early search decisions using decision_comparison.csv and bounded search_traces.csv; distinguish expansions from playback.
   - Discuss unsuccessful games using failures.csv and verified best-progress paths.
   - Do not compare win rates across differing budgets without qualification.
7. Conclusion and future work: compare strengths, limits, uncertainty; run larger-budget evaluation on an idle shared environment, coordinate team changes and validate deployment on macOS.
8. References: add actual sources used by the team and course materials.

This outline remains a template, not a completed submission. Use the actual
data and disclose experiment constraints. Do not claim personal contributions
without verifying team authorship.
