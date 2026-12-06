from solitaire.cards import Card


class GameState:

    def __init__(self, stock=None, waste=None, tableau=None, foundations=None):

        #cards waiting to be drawn
        if stock is None:
            self.stock = []
        else:
            self.stock = stock

        #cards that have been drawn
        if waste is None:
            self.waste = []
        else:
            self.waste = waste

        #seven columns on the playing board
        if tableau is None:
            self.tableau = [[], [], [], [], [], [], []]
        else:
            self.tableau = tableau

        #four foundation piles
        if foundations is None:
            self.foundations = {
                "Hearts": [],
                "Diamonds": [],
                "Clubs": [],
                "Spades": []
            }
        else:
            self.foundations = foundations

    #create an independent copy of the game state
    def copy(self):

        new_stock = []
        new_waste = []
        new_tableau = []
        new_foundations = {}

        # copy stock cards
        for card in self.stock:
            new_stock.append(
                Card(card.suit, card.rank, card.face_up)
            )

        # copy waste cards
        for card in self.waste:
            new_waste.append(
                Card(card.suit, card.rank, card.face_up)
            )

        # copy each tableau column
        for column in self.tableau:

            new_column = []

            for card in column:
                new_column.append(
                    Card(card.suit, card.rank, card.face_up)
                )

            new_tableau.append(new_column)

        # copy foundation piles
        for suit in self.foundations:

            new_foundations[suit] = []

            for card in self.foundations[suit]:
                new_foundations[suit].append(
                    Card(card.suit, card.rank, card.face_up)
                )

        return GameState(
            new_stock,
            new_waste,
            new_tableau,
            new_foundations
        )

    #create a unique description of the current game state
    def get_key(self):

        stock_key = tuple(
            (card.suit, card.rank, card.face_up)
            for card in self.stock
        )

        waste_key = tuple(
            (card.suit, card.rank, card.face_up)
            for card in self.waste
        )

        tableau_key = tuple(
            tuple(
                (card.suit, card.rank, card.face_up)
                for card in column
            )
            for column in self.tableau
        )

        foundation_key = tuple(
            (
                suit,
                tuple(
                    (card.suit, card.rank, card.face_up)
                    for card in self.foundations[suit]
                )
            )
            for suit in ("Hearts", "Diamonds", "Clubs", "Spades")
        )

        return (
            stock_key,
            waste_key,
            tableau_key,
            foundation_key
        )

    #xheck whether all cards have reached the foundations
    def is_won(self):

        total_cards = 0

        for suit in self.foundations:
            total_cards += len(self.foundations[suit])

        return total_cards == 52
