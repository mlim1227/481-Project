
from solitaire.cards import Card
from solitaire.state import GameState

from solitaire.rules import (
    get_legal_moves,
    apply_move
)


def test_empty_game_has_no_tableau_moves():

    state = GameState()

    moves = get_legal_moves(state)

    assert moves == []


def test_stock_draw_is_available():

    state = GameState()

    state.stock.append(
        Card("Hearts", "Ace", False)
    )

    moves = get_legal_moves(state)

    assert moves[0]["type"] == "draw_stock"


def test_draw_stock_creates_new_state():

    state = GameState()

    state.stock.append(
        Card("Hearts", "Ace", False)
    )

    move = {
        "type": "draw_stock"
    }

    new_state = apply_move(state, move)

    assert len(state.stock) == 1
    assert len(state.waste) == 0

    assert len(new_state.stock) == 0
    assert len(new_state.waste) == 1

    assert new_state.waste[-1].face_up is True


def test_waste_to_foundation_is_generated():

    state = GameState()

    state.waste.append(
        Card("Hearts", "Ace", True)
    )

    moves = get_legal_moves(state)

    move_types = [move["type"] for move in moves]

    assert "waste_to_foundation" in move_types


def test_waste_to_tableau_is_generated():

    state = GameState()

    state.waste.append(
        Card("Hearts", "6", True)
    )

    state.tableau[0].append(
        Card("Spades", "7", True)
    )

    moves = get_legal_moves(state)

    matching_moves = [
        move for move in moves
        if move["type"] == "waste_to_tableau"
        and move["destination"] == 0
    ]

    assert len(matching_moves) == 1


def test_tableau_sequence_move_is_generated():

    state = GameState()

    state.tableau[0] = [
        Card("Hearts", "8", True),
        Card("Spades", "7", True),
        Card("Diamonds", "6", True)
    ]

    state.tableau[1] = [
        Card("Clubs", "9", True)
    ]

    moves = get_legal_moves(state)

    matching_moves = [
        move for move in moves
        if move["type"] == "tableau_to_tableau"
        and move["source"] == 0
        and move["start_index"] == 0
        and move["destination"] == 1
    ]

    assert len(matching_moves) == 1


def test_tableau_to_foundation_is_generated():

    state = GameState()

    state.tableau[0].append(
        Card("Hearts", "Ace", True)
    )

    moves = get_legal_moves(state)

    move_types = [move["type"] for move in moves]

    assert "tableau_to_foundation" in move_types


def test_foundation_to_tableau_is_generated():

    state = GameState()

    state.foundations["Hearts"].append(
        Card("Hearts", "Ace", True)
    )

    state.tableau[0].append(
        Card("Spades", "2", True)
    )

    moves = get_legal_moves(state)

    matching_moves = [
        move for move in moves
        if move["type"] == "foundation_to_tableau"
        and move["suit"] == "Hearts"
        and move["destination"] == 0
    ]

    assert len(matching_moves) == 1


def test_apply_move_does_not_change_original_state():

    state = GameState()

    state.stock.append(
        Card("Spades", "King", False)
    )

    new_state = apply_move(
        state,
        {"type": "draw_stock"}
    )

    assert len(state.stock) == 1
    assert len(state.waste) == 0

    assert len(new_state.stock) == 0
    assert len(new_state.waste) == 1


def test_recycle_stock_is_generated():

    state = GameState()

    state.waste.append(
        Card("Hearts", "Ace", True)
    )

    moves = get_legal_moves(state)

    move_types = [move["type"] for move in moves]

    assert "recycle_stock" in move_types


def test_recycle_stock_returns_cards_face_down():

    state = GameState()

    state.waste.append(
        Card("Hearts", "Ace", True)
    )

    new_state = apply_move(
        state,
        {"type": "recycle_stock"}
    )

    assert len(new_state.stock) == 1
    assert len(new_state.waste) == 0

    assert new_state.stock[-1].face_up is False


def test_unknown_move_raises_error():

    state = GameState()

    move = {
        "type": "unknown_move"
    }

    try:
        apply_move(state, move)
        assert False, "Expected ValueError"

    except ValueError:
        assert True
