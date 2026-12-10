"""Role 1: engine invariants and DFS instrumentation."""
import random

import pytest

from solitaire.cards import Card
from solitaire.game import SolitaireGame
from solitaire.rules import apply_move, get_legal_moves
from solitaire.solvers import astar, bfs, dfs, greedy
from solitaire.state import GameState
from test_solvers import check_board, replay


@pytest.mark.parametrize('seed', range(10))
def test_every_generated_successor_preserves_board(seed):
    state = SolitaireGame(seed=seed).state
    rng = random.Random(seed)
    for _ in range(30):
        before = state.get_key()
        moves = get_legal_moves(state)
        assert state.get_key() == before
        if not moves:
            break
        successors = []
        for move in moves:
            successor = apply_move(state, move)
            check_board(successor)
            assert state.get_key() == before
            successors.append(successor)
        state = rng.choice(successors)


@pytest.mark.parametrize('prioritize', [False, True])
def test_dfs_metric_accounting(prioritize):
    state = SolitaireGame(seed=42).state
    result = dfs.solve(state, max_states=1000, prioritize_moves=prioritize,
                       trace_limit=3)
    assert result['states_generated'] == (result['states_enqueued'] - 1
                                          + result['duplicates_skipped'])
    assert result['mean_branching_factor'] == pytest.approx(
        result['states_generated'] / result['expanded_nodes'])
    assert result['max_depth_reached'] <= 300
    assert result['peak_frontier'] <= result['states_enqueued']
    assert 0 <= result['best_foundation_count'] <= 52
    assert len(result['trace']) == 3
    for row in result['trace']:
        if prioritize:
            priorities = [child['priority'] for child in row['children']]
            assert priorities == sorted(priorities)
    if result['solved']:
        replay(state, result)
        assert result['best_foundation_count'] == 52


def test_dfs_cycle_metrics():
    state = GameState(stock=[Card('Hearts', '2')])
    result = dfs.solve(state, max_states=10, trace_limit=10)
    assert result['states_explored'] == 2
    assert result['states_generated'] == 2
    assert result['duplicates_skipped'] == 1
    assert result['states_enqueued'] == 2
    assert result['peak_frontier'] == 1
    assert result['max_depth_reached'] == 1
    assert result['trace'][-1]['children'][0]['outcome'] == 'duplicate'


def test_trace_does_not_change_solution():
    state = SolitaireGame(seed=42).state
    a = dfs.solve(state, max_states=1000)
    b = dfs.solve(state, max_states=1000, trace_limit=5)
    assert a['solution'] == b['solution']
    assert a['states_explored'] == b['states_explored']
    assert a['trace'] == []


@pytest.mark.parametrize('solve', [dfs.solve, bfs.solve, astar.solve, greedy.solve],
                         ids=['DFS', 'BFS', 'A*', 'Greedy'])
def test_all_solvers_replay_reachable_three_move_endgame(solve):
    state = SolitaireGame(seed=42).state
    full = dfs.solve(state, max_states=1000)
    assert full['solved']
    for move in full['solution'][:-3]:
        state = apply_move(state, move)
    before = state.get_key()
    result = solve(state, max_states=1000, max_depth=3)
    replay(state, result)
    assert result['solution_length'] == 3
    assert state.get_key() == before
