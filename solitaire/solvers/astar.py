"""A* Search solver for Klondike Solitaire."""

import heapq
from itertools import count
from time import perf_counter

from solitaire.rules import get_legal_moves, apply_move


def _heuristic(state):
    """
    Estimate the minimum number of moves remaining.

    Every card must eventually be moved to a foundation.
    """

    foundation_cards = sum(
        len(pile)
        for pile in state.foundations.values()
    )

    return 52 - foundation_cards


def _build_solution(parent, goal_key):
    """Reconstruct the move sequence from the parent map."""

    solution = []
    current_key = goal_key

    while parent[current_key] is not None:
        previous_key, move = parent[current_key]
        solution.append(move)
        current_key = previous_key

    solution.reverse()
    return solution


def solve(initial_state, max_states=50000, max_depth=None):
    """
    Solve a Solitaire state using A* Search.

    Args:
        initial_state: Starting GameState.
        max_states: Maximum number of states to explore.
        max_depth: Optional maximum path cost.

    Returns:
        Dictionary containing solution and search statistics.
    """

    start_time = perf_counter()

    initial_state = initial_state.copy()
    initial_key = initial_state.get_key()

    if initial_state.is_won():
        return {
            "algorithm": "A*",
            "solved": True,
            "solution": [],
            "solution_length": 0,
            "states_explored": 0,
            "runtime": perf_counter() - start_time,
            "reason": "already_solved"
        }

    # A counter prevents Python from comparing GameState objects
    # when two priority values are equal.
    tie_breaker = count()

    # Priority queue entries: (f_score, g_score, tie, state, key)
    frontier = []

    initial_g = 0
    initial_h = _heuristic(initial_state)

    heapq.heappush(
        frontier,
        (
            initial_g + initial_h,
            initial_g,
            next(tie_breaker),
            initial_state,
            initial_key
        )
    )

    best_g = {
        initial_key: 0
    }

    parent = {
        initial_key: None
    }

    states_explored = 0
    reason = "frontier_exhausted"

    while frontier:

        (
            f_score,
            current_g,
            _,
            current_state,
            current_key
        ) = heapq.heappop(frontier)

        # Ignore an outdated queue entry.
        if current_g != best_g.get(current_key):
            continue

        if states_explored >= max_states:
            reason = "max_states"
            break

        states_explored += 1

        if current_state.is_won():
            solution = _build_solution(parent, current_key)

            return {
                "algorithm": "A*",
                "solved": True,
                "status": "Solved",
                "solution": solution,
                "solution_length": len(solution),
                "states_explored": states_explored,
                "runtime": perf_counter() - start_time,
                "reason": "solved"
            }

        if max_depth is not None and current_g >= max_depth:
            continue

        for move in get_legal_moves(current_state):

            next_state = apply_move(current_state, move)
            next_key = next_state.get_key()

            next_g = current_g + 1

            if next_g >= best_g.get(next_key, float("inf")):
                continue

            best_g[next_key] = next_g
            parent[next_key] = (current_key, move)

            next_h = _heuristic(next_state)
            next_f = next_g + next_h

            heapq.heappush(
                frontier,
                (
                    next_f,
                    next_g,
                    next(tie_breaker),
                    next_state,
                    next_key
                )
            )

    return {
        "algorithm": "A*",
        "solved": False,
        "solution": [],
        "solution_length": None,
        "states_explored": states_explored,
        "runtime": perf_counter() - start_time,
        "reason": "Not Solved"
    }
