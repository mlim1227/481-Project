"""Greedy solver using the shared search and result interface."""
from solitaire.solvers.common import solve_search


def solve(state, *, max_states=5000, time_limit=10.0, cancelled=None, weights=None, trace_limit=0):
    return solve_search(state, "Greedy", max_states=max_states,
                        time_limit=time_limit, cancelled=cancelled, weights=weights, trace_limit=trace_limit)
