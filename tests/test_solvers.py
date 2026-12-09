"""Test all algorithms against the same near-win and bounded states."""
import pytest

from solitaire.cards import Card, RANKS, SUITS
from solitaire.game import SolitaireGame
from solitaire.rules import apply_move, get_legal_moves
from solitaire.solvers import SOLVERS
from solitaire.solvers.common import heuristic
from solitaire.state import GameState


def near_win(stock=False):
    state = GameState()
    for suit in SUITS:
        state.foundations[suit] = [Card(suit, rank, True) for rank in RANKS]
    king = state.foundations["Hearts"].pop()
    king.face_up = not stock
    (state.stock if stock else state.tableau[0]).append(king)
    return state


@pytest.mark.parametrize("name", SOLVERS)
@pytest.mark.parametrize("stock", [False, True])
def test_solver_returns_valid_solution_without_mutating_input(name, stock):
    state = near_win(stock)
    key = state.get_key()
    result = SOLVERS[name](state, max_states=2000, time_limit=3)
    assert result.solved
    assert result.states_explored >= 1
    assert result.states_generated >= result.states_explored
    assert result.runtime_seconds >= 0
    assert state.get_key() == key
    for move in result.moves:
        assert move in get_legal_moves(state)
        state = apply_move(state, move)
    assert state.is_won()
    if name in ("BFS", "A*"):
        assert len(result.moves) == (2 if stock else 1)


@pytest.mark.parametrize("name", SOLVERS)
def test_already_won(name):
    state = near_win()
    state.foundations["Hearts"].append(state.tableau[0].pop())
    result = SOLVERS[name](state)
    assert result.solved and result.moves == []
    assert result.states_explored == 1


@pytest.mark.parametrize("name", SOLVERS)
def test_exhausted(name):
    result = SOLVERS[name](GameState())
    assert result.status == "exhausted"
    assert result.states_explored == 1 and result.moves == []


@pytest.mark.parametrize("name", SOLVERS)
def test_cycle_detection(name):
    state = GameState(stock=[Card("Hearts", "2", False)])
    result = SOLVERS[name](state)
    # Draw then recycle returns to exactly the initial state.
    assert result.status == "exhausted"
    assert result.states_explored == 2


@pytest.mark.parametrize("name", SOLVERS)
def test_state_limit(name):
    result = SOLVERS[name](SolitaireGame(seed=42).get_state(), max_states=1)
    assert result.status == "state_limit"
    assert result.states_explored == 1
    assert result.moves == []


@pytest.mark.parametrize("name", SOLVERS)
def test_cancelled(name):
    result = SOLVERS[name](near_win(), cancelled=lambda: True)
    assert result.status == "cancelled"
    assert result.states_explored == 0


@pytest.mark.parametrize("name", SOLVERS)
def test_time_limit(name):
    result = SOLVERS[name](near_win(), time_limit=1e-12)
    assert result.status == "time_limit"


@pytest.mark.parametrize("name", SOLVERS)
def test_invalid_input_limits(name):
    with pytest.raises(ValueError):
        SOLVERS[name](near_win(), max_states=0)


def test_admissible_heuristic_known_solution():
    assert heuristic(near_win()) == 1
    assert heuristic(near_win(stock=True)) == 2
