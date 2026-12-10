"""Greedy Best-First Search solver for Klondike Solitaire."""

import heapq
from itertools import count
from time import perf_counter

from solitaire.rules import get_legal_moves, apply_move
from solitaire.analysis_view import candidate


def _heuristic(state):
    """
    Estimate how promising a state is.

    Lower scores are preferred.
    """

    foundation_cards = sum(
        len(pile)
        for pile in state.foundations.values()
    )

    hidden_tableau_cards = sum(
        1
        for column in state.tableau
        for card in column
        if not card.face_up
    )

    visible_tableau_cards = sum(
        1
        for column in state.tableau
        for card in column
        if card.face_up
    )

    remaining_cards = 52 - foundation_cards

    score = (
        remaining_cards * 10
        + hidden_tableau_cards * 3
        - visible_tableau_cards * 0.25
    )

    return score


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


def solve(initial_state, max_states=50000, max_depth=300, *, observer=None):
    """
    Solve a Solitaire state using Greedy Best-First Search.

    Args:
        initial_state: Starting GameState.
        max_states: Maximum number of states to explore.
        max_depth: Maximum path depth.

    Returns:
        Dictionary containing solution and search statistics.
    """

    start_time = perf_counter()

    initial_state = initial_state.copy()
    initial_key = initial_state.get_key()

    if initial_state.is_won():
        return {
            "algorithm": "Greedy",
            "solved": True,
            "solution": [],
            "solution_length": 0,
            "states_explored": 0,
            "runtime": perf_counter() - start_time,
            "reason": "already_solved"
        }

    tie_breaker = count()

    # Priority queue entries: (heuristic, tie, state, key, depth)
    frontier = []

    heapq.heappush(
        frontier,
        (
            _heuristic(initial_state),
            next(tie_breaker),
            initial_state,
            initial_key,
            0
        )
    )

    visited = {
        initial_key
    }

    parent = {
        initial_key: None
    }

    states_explored = 0
    reason = "frontier_exhausted"

    while frontier:

        if states_explored >= max_states:
            reason = "max_states"
            break

        (
            current_score,
            _,
            current_state,
            current_key,
            depth
        ) = heapq.heappop(frontier)

        states_explored += 1
        observing = observer is not None and observer.wants_frame()
        rows, accepted = [], []

        if current_state.is_won():
            if observing:
                observer.capture(current_state, states_explored, depth, rows, frontier, "Goal reached")
            solution = _build_solution(parent, current_key)

            return {
                "algorithm": "Greedy",
                "solved": True,
                "solution": solution,
                "solution_length": len(solution),
                "states_explored": states_explored,
                "runtime": perf_counter() - start_time,
                "reason": "solved"
            }

        if depth >= max_depth:
            if observing:
                rows = [candidate("greedy", current_state, m, depth, "depth cutoff") for m in get_legal_moves(current_state)]
                observer.capture(current_state, states_explored, depth, rows, frontier, "Depth cutoff")
            continue

        for move in get_legal_moves(current_state):

            next_state = apply_move(current_state, move)
            next_key = next_state.get_key()

            rejected = next_key in visited
            if observing:
                rows.append(candidate("greedy", current_state, move, depth, "duplicate" if rejected else "queued", next_state))
                if not rejected:
                    accepted.append(next_key)
            if rejected:
                continue

            visited.add(next_key)

            parent[next_key] = (current_key, move)

            heapq.heappush(
                frontier,
                (
                    _heuristic(next_state),
                    next(tie_breaker),
                    next_state,
                    next_key,
                    depth + 1
                )
            )

        if observing:
            observer.capture(current_state, states_explored, depth, rows, frontier,
                             "Expanded" if accepted else "No new successors", accepted)

    return {
        "algorithm": "Greedy",
        "solved": False,
        "solution": [],
        "solution_length": None,
        "states_explored": states_explored,
        "runtime": perf_counter() - start_time,
        "reason": reason
    }
