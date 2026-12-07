"""Depth-First Search solver for Klondike Solitaire."""

from time import perf_counter

from solitaire.rules import get_legal_moves, apply_move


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


def solve(initial_state, max_states=50000, max_depth=300):
    """
    Solve a Solitaire state using Depth-First Search.

    Args:
        initial_state: Starting GameState.
        max_states: Maximum number of states to explore.
        max_depth: Maximum search depth.

    Returns:
        Dictionary containing solution and search statistics.
    """

    start_time = perf_counter()

    initial_state = initial_state.copy()
    initial_key = initial_state.get_key()

    if initial_state.is_won():
        return {
            "algorithm": "DFS",
            "solved": True,
            "solution": [],
            "solution_length": 0,
            "states_explored": 0,
            "runtime": perf_counter() - start_time,
            "reason": "already_solved"
        }

    # Each stack entry contains state, key, and depth.
    frontier = [
        (initial_state, initial_key, 0)
    ]

    # Store the shallowest depth at which each state was found.
    best_depth = {
        initial_key: 0
    }

    parent = {
        initial_key: None
    }

    states_explored = 0
    reason = "frontier_exhausted"

    while frontier:

        current_state, current_key, depth = frontier.pop()

        # Ignore outdated entries.
        if depth != best_depth.get(current_key):
            continue

        if states_explored >= max_states:
            reason = "max_states"
            break

        states_explored += 1

        if current_state.is_won():
            solution = _build_solution(parent, current_key)

            return {
                "algorithm": "DFS",
                "solved": True,
                "status": "Solved",
                "solution": solution,
                "solution_length": len(solution),
                "states_explored": states_explored,
                "runtime": perf_counter() - start_time,
                "reason": "solved"
            }

        if depth >= max_depth:
            continue

        moves = get_legal_moves(current_state)

        for move in reversed(moves):

            next_state = apply_move(current_state, move)
            next_key = next_state.get_key()

            next_depth = depth + 1

            if next_depth >= best_depth.get(next_key, float("inf")):
                continue

            best_depth[next_key] = next_depth
            parent[next_key] = (current_key, move)

            frontier.append((
                next_state,
                next_key,
                next_depth
            ))

    return {
        "algorithm": "DFS",
        "solved": False,
        "solution": [],
        "solution_length": None,
        "states_explored": states_explored,
        "runtime": perf_counter() - start_time,
        "reason": reason
    }
