
from solitaire.cards import Card
from solitaire.state import GameState


def test_game_state_starts_empty():

    #create a new empty board
    state = GameState()

    assert len(state.stock) == 0
    assert len(state.waste) == 0
    assert len(state.tableau) == 7

    assert len(state.foundations) == 4


def test_tableau_has_seven_columns():

    state = GameState()

    assert len(state.tableau) == 7

    for column in state.tableau:
        assert len(column) == 0


def test_foundations_have_four_suits():

    state = GameState()

    assert "Hearts" in state.foundations
    assert "Diamonds" in state.foundations
    assert "Clubs" in state.foundations
    assert "Spades" in state.foundations


def test_cards_can_be_added_to_game_state():

    state = GameState()

    card = Card("Hearts", "Ace", True)

    state.stock.append(card)

    assert len(state.stock) == 1
    assert state.stock[0].rank == "Ace"


def test_copy_creates_independent_state():

    state = GameState()

    state.stock.append(Card("Hearts", "Ace", True))

    copied_state = state.copy()

    copied_state.stock.append(Card("Spades", "King", False))

    assert len(state.stock) == 1
    assert len(copied_state.stock) == 2


def test_copied_state_has_same_key():

    state = GameState()

    state.stock.append(Card("Hearts", "Ace", True))

    copied_state = state.copy()

    assert state.get_key() == copied_state.get_key()


def test_different_states_have_different_keys():

    state1 = GameState()
    state2 = GameState()

    state1.stock.append(Card("Hearts", "Ace", True))
    state2.stock.append(Card("Spades", "King", True))

    assert state1.get_key() != state2.get_key()


def test_game_is_not_won_at_start():

    state = GameState()

    assert state.is_won() is False


def test_game_is_won_when_all_foundations_are_complete():

    state = GameState()

    for suit in state.foundations:

        for rank in [
            "Ace", "2", "3", "4", "5", "6", "7",
            "8", "9", "10", "Jack", "Queen", "King"
        ]:

            state.foundations[suit].append(
                Card(suit, rank, True)
            )

    assert state.is_won() is True


def test_state_key_includes_card_visibility():
    state = GameState(stock=[Card("Hearts", "Ace", False)])
    copy = state.copy()
    copy.stock[0].face_up = True
    assert copy.get_key() != state.get_key()
    assert not state.stock[0].face_up


def test_state_key_includes_stock_order():
    state = GameState(stock=[Card("Hearts", "Ace"), Card("Clubs", "2")])
    copy = state.copy()
    copy.stock.reverse()
    assert copy.get_key() != state.get_key()


def test_state_copy_has_independent_cards_in_all_piles():
    state = GameState(stock=[Card("Hearts", "2")],
                      waste=[Card("Clubs", "2", True)])
    state.tableau[0] = [Card("Spades", "King", True)]
    state.foundations["Diamonds"] = [Card("Diamonds", "Ace", True)]
    before = state.get_key()
    copy = state.copy()
    for card in (copy.stock[0], copy.waste[0], copy.tableau[0][0],
                 copy.foundations["Diamonds"][0]):
        card.face_up = not card.face_up
    assert state.get_key() == before
    assert copy.get_key() != before
