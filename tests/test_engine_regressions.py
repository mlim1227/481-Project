"""Regression tests for shared rules and controller consistency."""

import pytest

from solitaire import Card, Deck
from solitaire.cards import Card as CoreCard, Deck as CoreDeck
from solitaire.game import SolitaireGame
from solitaire.rules import apply_move, get_legal_moves, move_tableau_to_tableau
from solitaire.state import GameState


def test_public_card_types_are_the_core_types():
    assert Card is CoreCard
    assert Deck is CoreDeck
    assert isinstance(Deck().deal(), Card)


@pytest.mark.parametrize("move", [
    {"type": "tableau_to_tableau", "source": 0, "start_index": 0, "destination": 1},
    {"type": "waste_to_tableau", "destination": 1},
    {"type": "foundation_to_tableau", "suit": "Hearts", "destination": 1},
])
def test_cannot_place_on_hidden_tableau_card(move):
    state = GameState()
    state.tableau[1] = [Card("Spades", "2", False)]
    ace = Card("Hearts", "Ace", True)
    if move["type"] == "tableau_to_tableau":
        state.tableau[0] = [ace]
        assert not move_tableau_to_tableau(state, 0, 1)
    elif move["type"] == "waste_to_tableau":
        state.waste = [ace]
    else:
        state.foundations["Hearts"] = [ace]
    before = state.get_key()

    assert move not in get_legal_moves(state)
    with pytest.raises(ValueError):
        apply_move(state, move)
    assert state.get_key() == before


@pytest.mark.parametrize("move", [
    {"type": "waste_to_foundation"},
    {"type": "waste_to_tableau", "destination": 0},
    {"type": "foundation_to_tableau", "suit": "Hearts", "destination": 0},
])
def test_hidden_source_card_cannot_move(move):
    state = GameState()
    if move["type"] == "waste_to_foundation":
        state.waste = [Card("Hearts", "Ace", False)]
    elif move["type"] == "waste_to_tableau":
        state.waste = [Card("Hearts", "King", False)]
    else:
        state.foundations["Hearts"] = [Card("Hearts", "King", False)]
    assert move not in get_legal_moves(state)
    with pytest.raises(ValueError):
        apply_move(state, move)


def test_controller_and_search_draw_and_recycle_match():
    game = SolitaireGame(seed=42)
    simulated = game.state.copy()
    for _ in range(24):
        assert game.draw_card() is True
        simulated = apply_move(simulated, {"type": "draw_stock"})
        assert game.state.get_key() == simulated.get_key()

    assert game.draw_card() is False  # Existing controller return convention.
    simulated = apply_move(simulated, {"type": "recycle_stock"})
    assert game.state.get_key() == simulated.get_key()


def test_early_recycle_is_rejected_by_generator_and_transition():
    game = SolitaireGame(seed=42)
    game.draw_card()
    state = game.state
    before = state.get_key()
    move = {"type": "recycle_stock"}
    assert move not in get_legal_moves(state)
    with pytest.raises(ValueError):
        apply_move(state, move)
    assert state.get_key() == before
