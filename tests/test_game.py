
from solitaire.game import SolitaireGame


def test_game_starts_with_52_cards():

    game = SolitaireGame(seed=42)

    state = game.get_state()

    total_cards = len(state.stock) + len(state.waste)

    for column in state.tableau:
        total_cards += len(column)

    for suit in state.foundations:
        total_cards += len(state.foundations[suit])

    assert total_cards == 52


def test_game_starts_with_seven_columns():

    game = SolitaireGame(seed=42)

    state = game.get_state()

    assert len(state.tableau) == 7


def test_tableau_columns_have_correct_card_counts():

    game = SolitaireGame(seed=42)

    state = game.get_state()

    for index in range(7):
        assert len(state.tableau[index]) == index + 1


def test_only_top_tableau_cards_are_face_up():

    game = SolitaireGame(seed=42)

    state = game.get_state()

    for column in state.tableau:

        for card in column[:-1]:
            assert card.face_up is False

        assert column[-1].face_up is True


def test_stock_starts_with_24_cards():

    game = SolitaireGame(seed=42)

    state = game.get_state()

    assert len(state.stock) == 24


def test_waste_starts_empty():

    game = SolitaireGame(seed=42)

    state = game.get_state()

    assert len(state.waste) == 0


def test_drawing_card_moves_card_to_waste():

    game = SolitaireGame(seed=42)

    state = game.get_state()

    game.draw_card()

    assert len(state.stock) == 23
    assert len(state.waste) == 1

    assert state.waste[-1].face_up is True


def test_recycling_stock():

    game = SolitaireGame(seed=42)

    state = game.get_state()

    # Draw three cards
    game.draw_card()
    game.draw_card()
    game.draw_card()

    assert len(state.waste) == 3

    # Return them to the stock
    game.recycle_stock()

    assert len(state.waste) == 0
    assert len(state.stock) == 24

    for card in state.stock:
        assert card.face_up is False


def test_stock_recycles_when_empty():

    game = SolitaireGame(seed=42)

    state = game.get_state()

    # Draw all 24 cards
    for _ in range(24):
        game.draw_card()

    assert len(state.stock) == 0
    assert len(state.waste) == 24

    # Drawing again recycles the stock
    result = game.draw_card()

    assert result is False
    assert len(state.stock) == 24
    assert len(state.waste) == 0


def test_identical_seeds_create_identical_games():

    game1 = SolitaireGame(seed=42)
    game2 = SolitaireGame(seed=42)

    assert game1.state.get_key() == game2.state.get_key()


def test_game_is_not_won_at_start():

    game = SolitaireGame(seed=42)

    assert game.is_won() is False
