
"""Controls the lifecycle of a Klondike Solitaire game."""

from solitaire.cards import Deck
from solitaire.state import GameState


class SolitaireGame:

    def __init__(self, seed=None):

        self.seed = seed
        self.state = GameState()

        # Create and shuffle a new deck
        self.deck = Deck(seed)
        self.deck.shuffle()

        # Deal the cards into the Solitaire board
        self.deal_cards()

    # Set up the initial Solitaire board
    def deal_cards(self):

        # Deal seven tableau columns
        for column_number in range(7):

            # Each column receives one additional card
            for card_number in range(column_number + 1):

                card = self.deck.deal()

                # Only the last card in each column is face up
                if card_number == column_number:
                    card.face_up = True

                self.state.tableau[column_number].append(card)

        # All remaining cards go into the stock
        self.state.stock = self.deck.cards.copy()

        # The stock contains face-down cards
        for card in self.state.stock:
            card.face_up = False

    # Draw one card from the stock
    def draw_card(self):

        # If stock is empty, recycle the waste
        if len(self.state.stock) == 0:

            self.recycle_stock()
            return False

        # Remove the top stock card
        card = self.state.stock.pop()

        # Turn it face up
        card.face_up = True

        # Add it to the waste pile
        self.state.waste.append(card)

        return True

    # Move all waste cards back into the stock
    def recycle_stock(self):

        # Recycling is only legal after the stock has been exhausted.
        if self.state.stock or not self.state.waste:
            return False

        # Move cards back in reverse order
        while len(self.state.waste) > 0:

            card = self.state.waste.pop()

            card.face_up = False

            self.state.stock.append(card)

        return True

    # Check whether the game has been won
    def is_won(self):

        return self.state.is_won()

    # Return the current game state
    def get_state(self):

        return self.state
