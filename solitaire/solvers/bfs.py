"""Breadth-First Search solver for Klondike Solitaire."""

from collections import deque
from time import perf_counter

from solitaire.rules import get_legal_moves, apply_move
from solitaire.analysis_view import candidate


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


def solve(initial_state, max_states=50000, max_depth=None, *, observer=None):
    """
    Solve a Solitaire state using Breadth-First Search.

    Args:
        initial_state: Starting GameState.
        max_states: Maximum number of states to explore.
        max_depth: Optional maximum solution depth.

    Returns:
        Dictionary containing solution and search statistics.
    """

    start_time = perf_counter()

    initial_state = initial_state.copy()
    initial_key = initial_state.get_key()

    frontier = deque([
        (initial_state, initial_key, 0)
    ])

    visited = {initial_key}

    # Maps each state to its parent state and incoming move.
    parent = {
        initial_key: None
    }

    states_explored = 0
    reason = "frontier_exhausted"

    if initial_state.is_won():
        return {
            "algorithm": "BFS",
            "solved": True,
            "solution": [],
            "solution_length": 0,
            "states_explored": 0,
            "runtime": perf_counter() - start_time,
            "reason": "already_solved"
        }

    while frontier:

        current_state, current_key, depth = frontier.popleft()

        if states_explored >= max_states:
            reason = "max_states"
            break

        states_explored += 1
        observing = observer is not None and observer.wants_frame()
        rows, accepted = [], []

        if current_state.is_won():
            if observing:
                observer.capture(current_state, states_explored, depth, rows, frontier, "Goal reached")
            solution = _build_solution(parent, current_key)

            return {
                "algorithm": "BFS",
                "solved": True,
                "status": "Solved",
                "solution": solution,
                "solution_length": len(solution),
                "states_explored": states_explored,
                "runtime": perf_counter() - start_time,
                "reason": "solved"
            }

        if max_depth is not None and depth >= max_depth:
            if observing:
                rows = [candidate("bfs", current_state, m, depth, "depth cutoff") for m in get_legal_moves(current_state)]
                observer.capture(current_state, states_explored, depth, rows, frontier, "Depth cutoff")
            continue

        for move in get_legal_moves(current_state):

            next_state = apply_move(current_state, move)
            next_key = next_state.get_key()

            rejected = next_key in visited
            if observing:
                rows.append(candidate("bfs", current_state, move, depth, "duplicate" if rejected else "queued", next_state))
                if not rejected:
                    accepted.append(next_key)
            if rejected:
                continue

            visited.add(next_key)

            parent[next_key] = (current_key, move)

            frontier.append((
                next_state,
                next_key,
                depth + 1
            ))

        if observing:
            observer.capture(current_state, states_explored, depth, rows, frontier,
                             "Expanded" if accepted else "No new successors", accepted)

    return {
        "algorithm": "BFS",
        "solved": False,
        "solution": [],
        "solution_length": None,
        "states_explored": states_explored,
        "runtime": perf_counter() - start_time,
        "reason": reason
    }
