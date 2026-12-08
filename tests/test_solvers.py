"""Check all four solvers against the same game states and rules."""

import pytest

from solitaire.cards import Card, RANKS, SUITS
from solitaire.game import SolitaireGame
from solitaire.rules import apply_move, get_legal_moves
from solitaire.solvers import astar, bfs, dfs, greedy
from solitaire.state import GameState


SOLVERS = [dfs.solve, bfs.solve, astar.solve, greedy.solve]
SOLVER_NAMES = ["DFS", "BFS", "A*", "Greedy"]


def near_win(location=None):
    """A complete 52-card state, optionally one King away from winning."""
    state = GameState()
    for suit in SUITS:
        state.foundations[suit] = [Card(suit, rank, True) for rank in RANKS]
    if location is not None:
        card = state.foundations["Hearts"].pop()
        if location == "stock":
            card.face_up = False
            state.stock.append(card)
        else:
            state.tableau[0].append(card)
    return state


def check_board(state):
    """Independently verify card conservation and pile invariants."""
    cards = state.stock + state.waste
    assert all(not card.face_up for card in state.stock)
    assert all(card.face_up for card in state.waste)
    for column in state.tableau:
        cards += column
        visible = False
        for i, card in enumerate(column):
            if card.face_up:
                if visible:
                    previous = column[i - 1]
                    assert previous.color != card.color
                    assert previous.value == card.value + 1
                visible = True
            else:
                assert not visible
        if column:
            assert column[-1].face_up
    for suit, pile in state.foundations.items():
        cards += pile
        for value, card in enumerate(pile, start=1):
            assert card.suit == suit and card.value == value and card.face_up
    assert len(cards) == 52
    assert {(card.suit, card.rank) for card in cards} == {
        (suit, rank) for suit in SUITS for rank in RANKS
    }


def replay(initial, result):
    assert result["solved"]
    assert result["solution_length"] == len(result["solution"])
    state = initial.copy()
    check_board(state)
    for move in result["solution"]:
        assert move in get_legal_moves(state)
        state = apply_move(state, move)
        check_board(state)
    assert state.is_won()


@pytest.mark.parametrize("solve", SOLVERS, ids=SOLVER_NAMES)
def test_already_solved(solve):
    state = near_win()
    result = solve(state, max_states=100, max_depth=10)
    assert result["reason"] == "already_solved"
    assert result["solution"] == []
    assert result["states_explored"] == 0
    replay(state, result)


@pytest.mark.parametrize("solve", SOLVERS, ids=SOLVER_NAMES)
@pytest.mark.parametrize("location,depth", [("tableau", 1), ("stock", 2)])
def test_known_short_solution(solve, location, depth):
    state = near_win(location)
    before = state.get_key()
    result = solve(state, max_states=100, max_depth=depth)
    assert result["solution_length"] == depth
    replay(state, result)
    assert state.get_key() == before


@pytest.mark.parametrize("solve", SOLVERS, ids=SOLVER_NAMES)
def test_state_limit(solve):
    state = near_win("stock")
    before = state.get_key()
    result = solve(state, max_states=1, max_depth=10)
    assert not result["solved"]
    if solve is not astar.solve:
        assert result["reason"] == "max_states"
    assert result["states_explored"] == 1
    assert result["solution"] == []
    assert state.get_key() == before


@pytest.mark.parametrize("solve", SOLVERS, ids=SOLVER_NAMES)
def test_depth_limit(solve):
    state = near_win("stock")
    result = solve(state, max_states=100, max_depth=1)
    assert not result["solved"]
    assert result["solution_length"] is None


@pytest.mark.parametrize("solve", SOLVERS, ids=SOLVER_NAMES)
def test_empty_synthetic_state_exhausts_frontier(solve):
    # Reduced state for testing failure handling, not a real 52-card deal.
    result = solve(GameState(), max_states=10, max_depth=10)
    assert not result["solved"]
    if solve is not astar.solve:
        assert result["reason"] == "frontier_exhausted"
    assert result["states_explored"] == 1


@pytest.mark.parametrize("solve", SOLVERS, ids=SOLVER_NAMES)
def test_stock_recycle_cycle_terminates(solve):
    # Reduced cyclic state: a two cannot enter any foundation without an Ace.
    state = GameState(stock=[Card("Hearts", "2")])
    before = state.get_key()
    result = solve(state, max_states=10, max_depth=10)
    assert not result["solved"]
    if solve is not astar.solve:
        assert result["reason"] == "frontier_exhausted"
    assert result["states_explored"] == 2
    assert state.get_key() == before


def test_dfs_reports_depth_cutoff():
    result = dfs.solve(near_win("stock"), max_states=100, max_depth=1)
    assert result["reason"] == "max_depth"


def test_dfs_original_move_order_is_available():
    state = near_win("tableau")
    replay(state, dfs.solve(state, max_states=100, max_depth=1,
                            prioritize_moves=False))


@pytest.mark.parametrize("solve", [dfs.solve, greedy.solve], ids=["DFS", "Greedy"])
def test_seeded_full_game_solution(solve):
    state = SolitaireGame(seed=42).state
    before = state.get_key()
    result = solve(state, max_states=1000, max_depth=300)
    replay(state, result)
    assert state.get_key() == before


# @pytest.mark.xfail(strict=True, reason="A* returns a hard-coded failure reason")
@pytest.mark.parametrize("expected", ["max_states", "frontier_exhausted"])
def test_astar_reports_specific_failure_reason(expected):
    # The A* implementation is owned by another teammate.
    if expected == "max_states":
        result = astar.solve(near_win("stock"), max_states=1, max_depth=10)
    else:
        result = astar.solve(GameState(), max_states=10, max_depth=10)
    assert result["reason"] == expected
