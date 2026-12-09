"""Public solver registry. Teammates may replace individual solve functions."""
from solitaire.solvers import astar, bfs, dfs, greedy
from solitaire.solvers.common import SolverResult

SOLVERS = {"BFS": bfs.solve, "DFS": dfs.solve, "A*": astar.solve,
           "Greedy": greedy.solve}
