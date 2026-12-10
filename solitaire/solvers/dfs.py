"""Depth-First Search solver for Klondike Solitaire."""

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


def _move_priority(state, move):
    """Lower values are explored first; no legal moves are discarded."""
    kind = move["type"]
    if kind in ("tableau_to_foundation", "waste_to_foundation"):
        return 0
    if kind == "tableau_to_tableau":
        column = state.tableau[move["source"]]
        start = move["start_index"]
        if start > 0 and not column[start - 1].face_up:
            return 1  # Reveal a previously hidden card.
        return 4
    if kind == "waste_to_tableau":
        return 2
    if kind in ("draw_stock", "recycle_stock"):
        return 3
    return 5  # Foundation-to-tableau moves can undo progress.


def solve(initial_state, max_states=50000, max_depth=300,
          *, prioritize_moves=True, trace_limit=0, observer=None):
    """
    Solve a Solitaire state using Depth-First Search.

    Args:
        initial_state: Starting GameState.
        max_states: Maximum number of states to explore.
        max_depth: Maximum search depth (None disables the depth limit).
        prioritize_moves: Use domain-specific sibling ordering. Set False
            for uninformed DFS using the original legal-move order.
        trace_limit: Maximum number of expanded states to record, zero by default.

    Returns:
        Dictionary containing solution and search statistics.
    """

    start_time = perf_counter()

    initial_state = initial_state.copy()
    initial_key = initial_state.get_key()

    states_generated = 0  # Successor transitions evaluated, excluding root.
    states_enqueued = 1  # Root plus accepted successors.
    duplicates_skipped = 0
    reopened_states = 0
    stale_entries_skipped = 0
    peak_frontier = 1
    max_depth_reached = 0
    expanded_nodes = 0  # Nodes whose successors were actually generated.
    best_foundation_count = sum(map(len, initial_state.foundations.values()))
    trace = []

    def metrics():
        return {
            "states_generated": states_generated,
            "states_enqueued": states_enqueued,
            "duplicates_skipped": duplicates_skipped,
            "reopened_states": reopened_states,
            "stale_entries_skipped": stale_entries_skipped,
            "peak_frontier": peak_frontier,
            "max_depth_reached": max_depth_reached,
            "expanded_nodes": expanded_nodes,
            "mean_branching_factor": (states_generated / expanded_nodes
                                      if expanded_nodes else 0.0),
            "best_foundation_count": best_foundation_count,
            "trace": trace,
        }

    if initial_state.is_won():
        return {
            "algorithm": "DFS",
            "solved": True,
            "solution": [],
            "solution_length": 0,
            "states_explored": 0,
            "runtime": perf_counter() - start_time,
            "reason": "already_solved",
            **metrics()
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
    depth_cutoff = False

    while frontier:

        current_state, current_key, depth = frontier.pop()

        # Ignore outdated entries.
        if depth != best_depth.get(current_key):
            stale_entries_skipped += 1
            continue

        if states_explored >= max_states:
            reason = "max_states"
            break

        states_explored += 1
        observing = observer is not None and observer.wants_frame()
        rows, accepted = [], []
        max_depth_reached = max(max_depth_reached, depth)
        foundation_count = sum(map(len, current_state.foundations.values()))
        best_foundation_count = max(best_foundation_count, foundation_count)

        if current_state.is_won():
            if observing:
                observer.capture(current_state, states_explored, depth, rows, frontier, "Goal reached")
            solution = _build_solution(parent, current_key)

            return {
                "algorithm": "DFS",
                "solved": True,
                "status": "Solved",
                "solution": solution,
                "solution_length": len(solution),
                "states_explored": states_explored,
                "runtime": perf_counter() - start_time,
                "reason": "solved",
                **metrics()
            }

        moves = get_legal_moves(current_state)

        if max_depth is not None and depth >= max_depth:
            if moves:
                depth_cutoff = True
            if observing:
                rows = [candidate("dfs", current_state, m, depth, "depth cutoff") for m in moves]
                observer.capture(current_state, states_explored, depth, rows, frontier, "Depth cutoff")
            continue

        if prioritize_moves:
            moves.sort(key=lambda move: _move_priority(current_state, move))

        expanded_nodes += 1
        record = None
        if len(trace) < trace_limit:
            record = {"visit": states_explored, "depth": depth,
                      "foundation_count": foundation_count, "children": []}
            trace.append(record)

        for move in reversed(moves):
            states_generated += 1

            next_state = apply_move(current_state, move)
            next_key = next_state.get_key()

            next_depth = depth + 1

            previous_depth = best_depth.get(next_key)
            rejected = previous_depth is not None and next_depth >= previous_depth
            if record is not None:
                record["children"].append({
                    "move": dict(move), "priority": _move_priority(current_state, move),
                    "outcome": "duplicate" if rejected else (
                        "reopened" if previous_depth is not None else "enqueued")})
            if observing:
                rows.append(candidate("dfs", current_state, move, depth, "duplicate" if rejected else ("reopened" if previous_depth is not None else "queued"), next_state))
                if not rejected:
                    accepted.append(next_key)
            if rejected:
                duplicates_skipped += 1
                continue
            if previous_depth is not None:
                reopened_states += 1
            states_enqueued += 1

            best_depth[next_key] = next_depth
            parent[next_key] = (current_key, move)

            frontier.append((
                next_state,
                next_key,
                next_depth
            ))
        peak_frontier = max(peak_frontier, len(frontier))
        if record is not None:
            record["children"].reverse()  # Display in intended LIFO visit order.
        if observing:
            observer.capture(current_state, states_explored, depth, reversed(rows), frontier,
                             "Expanded" if accepted else "No new successors", accepted)

    if reason == "frontier_exhausted" and depth_cutoff:
        reason = "max_depth"

    return {
        "algorithm": "DFS",
        "solved": False,
        "solution": [],
        "solution_length": None,
        "states_explored": states_explored,
        "runtime": perf_counter() - start_time,
        "reason": reason,
        **metrics()
    }
