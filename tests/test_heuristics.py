import pytest
from solitaire.cards import Card, RANKS, SUITS
from solitaire.game import SolitaireGame
from solitaire.rules import apply_move, get_legal_moves
from solitaire.solvers import SOLVERS
from solitaire.solvers.heuristics import (
    ASTAR_PROFILES, GREEDY_PROFILES, Features, Weights, features, heuristic, greedy_heuristic,
)
from solitaire.state import GameState


def near_win():
    state = GameState()
    for suit in SUITS:
        state.foundations[suit] = [Card(suit, rank, True) for rank in RANKS]
    king = state.foundations["Hearts"].pop()
    king.face_up = False
    state.stock.append(king)
    return state


@pytest.mark.parametrize("weights", [(-1, 0, 1), (0, 0, 0), (float("nan"), 0, 1),
                                      (1, float("inf"), 0)])
def test_invalid_weights(weights):
    with pytest.raises(ValueError):
        Weights(*weights)


def test_default_scores():
    state = SolitaireGame(seed=42).get_state()
    assert features(state) == Features(52, 21, 24)
    assert heuristic(state) == 76
    assert greedy_heuristic(state) == 295


@pytest.mark.parametrize("name,weights", list(ASTAR_PROFILES.items()))
def test_astar_profiles_are_admissible_and_solve_shortest(name, weights):
    initial = near_win()
    assert weights.admissible
    assert weights.score(features(initial)) <= 2
    result = SOLVERS["A*"](initial, weights=weights)
    assert result.solved and len(result.moves) == 2


@pytest.mark.parametrize("name,weights", list(GREEDY_PROFILES.items()))
def test_greedy_profiles_return_valid_solution(name, weights):
    initial = near_win()
    result = SOLVERS["Greedy"](initial, weights=weights)
    assert result.solved
    for move in result.moves:
        assert move in get_legal_moves(initial)
        initial = apply_move(initial, move)
    assert initial.is_won()


def test_weighted_astar_rejects_nonadmissible_weights():
    with pytest.raises(ValueError):
        SOLVERS["A*"](near_win(), weights=Weights(4, 3, 1))


def test_uninformed_solver_rejects_weights():
    with pytest.raises(ValueError):
        SOLVERS["BFS"](near_win(), weights=Weights())


def test_zero_goal_scores():
    state = near_win()
    state.foundations["Hearts"].append(state.stock.pop())
    assert all(w.score(features(state)) == 0 for w in
               [*GREEDY_PROFILES.values(), *ASTAR_PROFILES.values()])


@pytest.mark.parametrize("algorithm", SOLVERS)
def test_diagnostic_and_progress_path(algorithm):
    initial = SolitaireGame(seed=3).get_state()
    result = SOLVERS[algorithm](initial, max_states=25, trace_limit=5)
    d = result.diagnostics
    assert len(result.trace) == 5
    assert [t.expansion for t in result.trace] == list(range(1, 6))
    assert result.trace[0].move is None
    assert d.max_depth >= max(t.depth for t in result.trace)
    assert d.peak_frontier >= max(t.frontier for t in result.trace)
    assert d.max_foundations >= max(t.foundations for t in result.trace)
    assert d.min_hidden <= min(t.hidden for t in result.trace)
    for move in d.best_path:
        assert move in get_legal_moves(initial)
        initial = apply_move(initial, move)
    assert features(initial).foundations == d.max_foundations
    assert result.moves == []


@pytest.mark.parametrize("algorithm", SOLVERS)
def test_duplicate_cycle_diagnostic(algorithm):
    state = GameState(stock=[Card("Hearts", "2", False)])
    r = SOLVERS[algorithm](state, trace_limit=10)
    assert r.status == "exhausted"
    assert r.diagnostics.duplicates == 1
    assert r.diagnostics.no_novel_states == 1
    assert r.diagnostics.dead_ends == 0


def test_trace_disabled_default_and_negative_rejected():
    assert SOLVERS["BFS"](near_win()).trace == []
    with pytest.raises(ValueError):
        SOLVERS["BFS"](near_win(), trace_limit=-1)


def test_trace_a_star_priority():
    result = SOLVERS["A*"](near_win(), trace_limit=20)
    for t in result.trace:
        assert t.priority == t.depth + t.heuristic
