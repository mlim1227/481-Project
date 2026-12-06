
import pytest

from solitaire.cards import Card, Deck, RANKS, SUITS


def test_deck_contains_52_cards():
    deck = Deck()

    assert deck.remaining() == 52


def test_deck_has_unique_cards():
    deck = Deck()

    identities = [
        (card.suit, card.rank)
        for card in deck.cards
    ]

    assert len(set(identities)) == 52


def test_deck_contains_all_suits_and_ranks():
    deck = Deck()

    assert {card.suit for card in deck.cards} == set(SUITS)
    assert {card.rank for card in deck.cards} == set(RANKS)


def test_card_color():
    assert Card("Hearts", "Ace").color == "red"
    assert Card("Spades", "King").color == "black"


def test_card_value():
    assert Card("Hearts", "Ace").value == 1
    assert Card("Spades", "10").value == 10
    assert Card("Clubs", "King").value == 13


def test_deal_removes_card():
    deck = Deck()

    card = deck.deal()

    assert isinstance(card, Card)
    assert deck.remaining() == 51


def test_cannot_deal_from_empty_deck():
    deck = Deck()

    for _ in range(52):
        deck.deal()

    with pytest.raises(ValueError):
        deck.deal()


def test_seeded_decks_are_reproducible():
    first = Deck(seed=42)
    second = Deck(seed=42)

    first.shuffle()
    second.shuffle()

    assert first.cards == second.cards
