
from solitaire.cards import Card
from solitaire.state import GameState

from solitaire.rules import (
    is_valid_sequence,
    can_move_tableau_sequence,
    move_tableau_sequence,
    can_move_foundation_to_tableau,
    move_foundation_to_tableau
)


def test_valid_sequence():

    cards = [
        Card("Hearts", "8", True),
        Card("Spades", "7", True),
        Card("Diamonds", "6", True)
    ]

    assert is_valid_sequence(cards)


def test_invalid_sequence_same_color():

    cards = [
        Card("Hearts", "8", True),
        Card("Diamonds", "7", True)
    ]

    assert not is_valid_sequence(cards)


def test_invalid_sequence_wrong_order():

    cards = [
        Card("Hearts", "8", True),
        Card("Spades", "6", True)
    ]

    assert not is_valid_sequence(cards)


def test_sequence_can_move_to_tableau():

    state = GameState()

    state.tableau[0] = [
        Card("Hearts", "8", True),
        Card("Spades", "7", True),
        Card("Diamonds", "6", True)
    ]

    state.tableau[1] = [
        Card("Clubs", "9", True)
    ]

    assert can_move_tableau_sequence(state, 0, 0, 1)


def test_sequence_moves_to_tableau():

    state = GameState()

    state.tableau[0] = [
        Card("Hearts", "Ace", False),
        Card("Hearts", "8", True),
        Card("Spades", "7", True),
        Card("Diamonds", "6", True)
    ]

    state.tableau[1] = [
        Card("Clubs", "9", True)
    ]

    result = move_tableau_sequence(state, 0, 1, 1)

    assert result is True

    assert len(state.tableau[0]) == 1

    assert state.tableau[0][-1].face_up is True

    assert len(state.tableau[1]) == 4

    assert state.tableau[1][-1].rank == "6"


def test_foundation_card_can_return_to_tableau():

    state = GameState()

    state.foundations["Hearts"] = [
        Card("Hearts", "Ace", True)
    ]

    state.tableau[0] = [
        Card("Spades", "2", True)
    ]

    assert can_move_foundation_to_tableau(
        state, "Hearts", 0
    )


def test_foundation_card_moves_to_tableau():

    state = GameState()

    state.foundations["Hearts"] = [
        Card("Hearts", "Ace", True)
    ]

    state.tableau[0] = [
        Card("Spades", "2", True)
    ]

    result = move_foundation_to_tableau(
        state, "Hearts", 0
    )

    assert result is True

    assert len(state.foundations["Hearts"]) == 0

    assert state.tableau[0][-1].rank == "Ace"
