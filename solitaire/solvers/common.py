"""Shared contract and graph-search engine for all Solitaire solvers.

All moves cost one (including stock draws and recycling). Search has complete
information about the deal, but may only apply legal moves. The input is never
mutated. A limit means "not solved within budget", not "impossible to solve".
"""
from collections import deque
from dataclasses import dataclass, field
from heapq import heappop, heappush
from itertools import count
from math import isfinite
from time import perf_counter
from typing import Callable, Literal

from solitaire.rules import apply_move, get_legal_moves
from solitaire.state import GameState
from solitaire.solvers.heuristics import (
    Weights, features, DEFAULT_ASTAR, DEFAULT_GREEDY, remaining, heuristic, greedy_heuristic
)

Move = dict
Status = Literal["solved", "exhausted", "state_limit", "time_limit", "cancelled"]


@dataclass
class Diagnostics:
    max_depth: int = 0
    duplicates: int = 0
    reopened: int = 0
    stale_pops: int = 0
    peak_frontier: int = 1
    max_foundations: int = 0
    min_hidden: int = 0
    initial_hidden: int = 0
    best_score: float | None = None
    dead_ends: int = 0
    no_novel_states: int = 0
    best_path: list[Move] = field(default_factory=list)


@dataclass
class TraceStep:
    expansion: int
    depth: int
    move: Move | None
    foundations: int
    hidden: int
    stock: int
    heuristic: float | None
    priority: float | None
    frontier: int
    legal_moves: int


@dataclass
class SolverResult:
    status: Status
    moves: list[Move]
    states_explored: int
    states_generated: int
    runtime_seconds: float
    diagnostics: Diagnostics = field(default_factory=Diagnostics)
    trace: list[TraceStep] = field(default_factory=list)

    @property
    def solved(self) -> bool:
        return self.status == "solved"


@dataclass(slots=True)
class Node:
    state: GameState
    key: tuple
    parent: "Node | None"
    move: Move | None
    depth: int
    score: float | None = None


def move_priority(move: Move) -> int:
    """DFS explores foundation moves before tableau, draw and reverse moves."""
    return {
        "waste_to_foundation": 0, "tableau_to_foundation": 0,
        "tableau_to_tableau": 1, "waste_to_tableau": 1,
        "draw_stock": 2, "recycle_stock": 2, "foundation_to_tableau": 3,
    }[move["type"]]


def solve_search(initial: GameState, algorithm: str, *,
                 max_states: int = 5000, time_limit: float = 10.0,
                 cancelled: Callable[[], bool] | None = None,
                 weights: Weights | None = None, trace_limit: int = 0) -> SolverResult:
    """Search until goal, exhaustion, cancellation or a resource limit.

    states_explored counts non-stale states expanded (goal included).
    states_generated counts accepted frontier entries, including the root.
    The state budget limits expansions, not the number of frontier entries.
    """
    if algorithm not in ("BFS", "DFS", "A*", "Greedy"):
        raise ValueError(f"Unknown algorithm: {algorithm}")
    if max_states < 1 or not isfinite(time_limit) or time_limit <= 0:
        raise ValueError("Search limits must be positive.")
    if trace_limit < 0:
        raise ValueError("Trace limit must be nonnegative.")
    if weights is not None and algorithm not in ("A*", "Greedy"):
        raise ValueError("Weights apply only to informed solvers.")
    weights = weights or (DEFAULT_ASTAR if algorithm == "A*" else DEFAULT_GREEDY)
    if algorithm == "A*" and not weights.admissible:
        raise ValueError("A* weights must preserve the admissible lower bound.")
    start = perf_counter()
    explored = 0
    generated = 1
    root = Node(initial.copy(), initial.get_key(), None, None, 0)
    serial = count()
    frontier = deque()
    heap = []
    best_depth = {root.key: 0}
    initial_features = features(root.state)
    diag = Diagnostics(max_foundations=initial_features.foundations,
                       min_hidden=initial_features.hidden,
                       initial_hidden=initial_features.hidden)
    trace = []
    best_node = root
    best_progress = (initial_features.foundations, -initial_features.hidden, -initial_features.stock)

    def path_to(node):
        path = []
        while node is not None and node.parent is not None:
            path.append(node.move)
            node = node.parent
        return list(reversed(path))

    def push(node):
        if algorithm == "A*":
            h = weights.score(features(node.state))
            node.score = h
            heappush(heap, (node.depth + h, h, next(serial), node))
        elif algorithm == "Greedy":
            h = weights.score(features(node.state))
            node.score = h
            heappush(heap, (h, node.depth, next(serial), node))
        else:
            frontier.append(node)
        diag.peak_frontier = max(diag.peak_frontier, len(frontier) + len(heap))

    def finish(status, node=None):
        diag.best_path = path_to(best_node)
        return SolverResult(status, path_to(node), explored, generated,
                            perf_counter() - start, diag, trace)

    def interrupted():
        if cancelled is not None and cancelled():
            return "cancelled"
        if perf_counter() - start >= time_limit:
            return "time_limit"
        return None

    push(root)
    while frontier or heap:
        stop = interrupted()
        if stop:
            return finish(stop)
        if heap:
            node = heappop(heap)[-1]
        elif algorithm == "BFS":
            node = frontier.popleft()
        else:
            node = frontier.pop()
        if algorithm == "A*" and node.depth != best_depth[node.key]:
            diag.stale_pops += 1
            continue
        if explored >= max_states:
            return finish("state_limit")
        explored += 1
        f = features(node.state)
        diag.max_depth = max(diag.max_depth, node.depth)
        diag.max_foundations = max(diag.max_foundations, f.foundations)
        diag.min_hidden = min(diag.min_hidden, f.hidden)
        if node.score is not None:
            diag.best_score = node.score if diag.best_score is None else min(diag.best_score, node.score)
        progress = (f.foundations, -f.hidden, -f.stock)
        if progress > best_progress:
            best_node, best_progress = node, progress
        won = node.state.is_won()
        moves = [] if won else get_legal_moves(node.state)
        if len(trace) < trace_limit:
            priority = (node.depth + node.score if algorithm == "A*" else
                        node.score if algorithm == "Greedy" else
                        node.depth if algorithm == "BFS" else None)
            trace.append(TraceStep(explored, node.depth, node.move, f.foundations, f.hidden,
                                   f.stock, node.score, priority, len(frontier) + len(heap), len(moves)))
        if won:
            return finish("solved", node)
        if not moves:
            diag.dead_ends += 1
        accepted = 0
        if algorithm == "DFS":
            # Stack pops last: reverse the desired exploration order.
            moves = sorted(moves, key=move_priority, reverse=True)
        for move in moves:
            stop = interrupted()
            if stop:
                return finish(stop)
            state = apply_move(node.state, move)
            key = state.get_key()
            depth = node.depth + 1
            if key in best_depth:
                if algorithm != "A*" or depth >= best_depth[key]:
                    diag.duplicates += 1
                    continue
                diag.reopened += 1
            best_depth[key] = depth
            push(Node(state, key, node, move, depth))
            generated += 1
            accepted += 1
        if moves and not accepted:
            diag.no_novel_states += 1
    return finish("exhausted")
