from solitaire.cards import Card
from solitaire.state import GameState

from solitaire.rules import (
    can_place_on_tableau,
    can_place_on_foundation,
    can_move_tableau_to_tableau,
    move_tableau_to_tableau,
    can_move_waste_to_foundation,
    move_waste_to_foundation,
    can_move_waste_to_tableau,
    move_waste_to_tableau,
    can_move_tableau_to_foundation,
    move_tableau_to_foundation
)


def test_red_card_can_move_to_black_card():

    red_six = Card("Hearts", "6", True)
    black_seven = Card("Spades", "7", True)

    assert can_place_on_tableau(red_six, black_seven)


def test_same_color_cards_cannot_be_placed_together():

    red_six = Card("Hearts", "6", True)
    red_seven = Card("Diamonds", "7", True)

    assert not can_place_on_tableau(red_six, red_seven)


def test_only_king_can_start_empty_column():

    king = Card("Spades", "King", True)
    queen = Card("Hearts", "Queen", True)

    assert can_place_on_tableau(king, None)
    assert not can_place_on_tableau(queen, None)


def test_ace_can_start_foundation():

    ace = Card("Hearts", "Ace", True)

    assert can_place_on_foundation(ace, [])


def test_two_can_be_placed_on_ace():

    ace = Card("Hearts", "Ace", True)
    two = Card("Hearts", "2", True)

    assert can_place_on_foundation(two, [ace])


def test_different_suit_cannot_enter_foundation():

    ace = Card("Hearts", "Ace", True)
    two = Card("Spades", "2", True)

    assert not can_place_on_foundation(two, [ace])


def test_tableau_move():

    state = GameState()

    state.tableau[0] = [
        Card("Hearts", "6", True)
    ]

    state.tableau[1] = [
        Card("Spades", "7", True)
    ]

    assert can_move_tableau_to_tableau(state, 0, 1)

    assert move_tableau_to_tableau(state, 0, 1)

    assert len(state.tableau[0]) == 0
    assert state.tableau[1][-1].rank == "6"


def test_invalid_tableau_move():

    state = GameState()

    state.tableau[0] = [
        Card("Hearts", "6", True)
    ]

    state.tableau[1] = [
        Card("Diamonds", "7", True)
    ]

    assert not can_move_tableau_to_tableau(state, 0, 1)


def test_waste_to_foundation():

    state = GameState()

    state.waste.append(Card("Hearts", "Ace", True))

    assert can_move_waste_to_foundation(state)

    assert move_waste_to_foundation(state)

    assert len(state.waste) == 0
    assert len(state.foundations["Hearts"]) == 1


def test_waste_to_tableau():

    state = GameState()

    state.waste.append(Card("Hearts", "6", True))

    state.tableau[0].append(
        Card("Spades", "7", True)
    )

    assert can_move_waste_to_tableau(state, 0)

    assert move_waste_to_tableau(state, 0)

    assert state.tableau[0][-1].rank == "6"


def test_tableau_to_foundation():

    state = GameState()

    state.tableau[0].append(
        Card("Hearts", "Ace", True)
    )

    assert can_move_tableau_to_foundation(state, 0)

    assert move_tableau_to_foundation(state, 0)

    assert len(state.tableau[0]) == 0
    assert len(state.foundations["Hearts"]) == 1


def test_hidden_card_cannot_move():

    state = GameState()

    state.tableau[0].append(
        Card("Hearts", "Ace", False)
    )

    assert not can_move_tableau_to_foundation(state, 0)
