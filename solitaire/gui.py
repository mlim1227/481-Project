
"""Improved graphical interface for Klondike Solitaire."""

import pygame

from solitaire.game import SolitaireGame

from solitaire.rules import (
    move_tableau_sequence,
    move_tableau_to_foundation,
    move_waste_to_tableau,
    move_waste_to_foundation,
    move_foundation_to_tableau
)


# Window settings
WIDTH = 900
HEIGHT = 760

CARD_WIDTH = 80
CARD_HEIGHT = 110

GREEN = (30, 110, 70)
WHITE = (255, 255, 255)
RED = (210, 30, 30)
BLACK = (20, 20, 20)
GOLD = (255, 210, 40)

SUITS = ["Hearts", "Diamonds", "Clubs", "Spades"]

SUIT_SYMBOLS = {
    "Hearts": "♥",
    "Diamonds": "♦",
    "Clubs": "♣",
    "Spades": "♠"
}


class SolitaireGUI:

    def __init__(self):

        pygame.init()

        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))

        pygame.display.set_caption("Solitaire Solver")

        self.clock = pygame.time.Clock()

        self.font = pygame.font.SysFont("Arial", 22)
        self.small_font = pygame.font.SysFont("Arial", 16)

        self.game = SolitaireGame()

        # Stores the currently selected card or sequence
        self.selected = None

        self.running = True

    # Draw text on the screen
    def draw_text(self, text, x, y, color=WHITE):

        image = self.font.render(str(text), True, color)

        self.screen.blit(image, (x, y))

    # Draw an empty card position
    def draw_empty_slot(self, x, y, selected=False):

        pygame.draw.rect(
            self.screen,
            (20, 85, 55),
            (x, y, CARD_WIDTH, CARD_HEIGHT),
            2,
            border_radius=6
        )

        if selected:

            pygame.draw.rect(
                self.screen,
                GOLD,
                (x, y, CARD_WIDTH, CARD_HEIGHT),
                4,
                border_radius=6
            )

    # Draw an individual card
    def draw_card(self, card, x, y, selected=False):

        rectangle = (x, y, CARD_WIDTH, CARD_HEIGHT)

        if card.face_up:

            pygame.draw.rect(
                self.screen,
                WHITE,
                rectangle,
                border_radius=6
            )

            pygame.draw.rect(
                self.screen,
                BLACK,
                rectangle,
                1,
                border_radius=6
            )

            if card.color == "red":
                color = RED
            else:
                color = BLACK

            symbol = SUIT_SYMBOLS[card.suit]

            self.draw_text(card.rank, x + 6, y + 5, color)
            self.draw_text(symbol, x + 6, y + 35, color)

        else:

            pygame.draw.rect(
                self.screen,
                (35, 65, 145),
                rectangle,
                border_radius=6
            )

            pygame.draw.rect(
                self.screen,
                WHITE,
                rectangle,
                2,
                border_radius=6
            )

            self.draw_text("SOL", x + 19, y + 43, WHITE)

        # Highlight selected cards
        if selected:

            pygame.draw.rect(
                self.screen,
                GOLD,
                rectangle,
                4,
                border_radius=6
            )

    # Draw the stock and waste piles
    def draw_stock_and_waste(self):

        state = self.game.get_state()

        stock_x = 35
        waste_x = 135
        top_y = 35

        if len(state.stock) > 0:

            self.draw_card(
                state.stock[-1],
                stock_x,
                top_y
            )

        else:

            self.draw_empty_slot(stock_x, top_y)

        # Draw the waste pile
        if len(state.waste) > 0:

            card = state.waste[-1]

            selected = (
                self.selected is not None
                and self.selected[0] == "waste"
            )

            self.draw_card(
                card,
                waste_x,
                top_y,
                selected
            )

        else:

            self.draw_empty_slot(waste_x, top_y)

        self.draw_text("STOCK", stock_x, 150)
        self.draw_text("WASTE", waste_x, 150)

    # Draw the four foundation piles
    def draw_foundations(self):

        state = self.game.get_state()

        for index in range(4):

            suit = SUITS[index]

            x = 475 + index * 105
            y = 35

            foundation = state.foundations[suit]

            selected = (
                self.selected is not None
                and self.selected[0] == "foundation"
                and self.selected[1] == suit
            )

            if len(foundation) > 0:

                self.draw_card(
                    foundation[-1],
                    x,
                    y,
                    selected
                )

            else:

                self.draw_empty_slot(x, y, selected)

                symbol = SUIT_SYMBOLS[suit]

                if suit in ["Hearts", "Diamonds"]:
                    color = RED
                else:
                    color = BLACK

                self.draw_text(
                    symbol,
                    x + 29,
                    y + 38,
                    color
                )

            self.draw_text(suit[:4], x + 10, 150)

    # Calculate the vertical position of each card
    def get_card_positions(self, column):

        positions = []

        current_y = 190

        for card in column:

            positions.append(current_y)

            if card.face_up:
                current_y += 30
            else:
                current_y += 22

        return positions

    # Draw the seven tableau columns
    def draw_tableau(self):

        state = self.game.get_state()

        for column_number in range(7):

            column = state.tableau[column_number]

            x = 35 + column_number * 120

            if len(column) == 0:

                self.draw_empty_slot(x, 190)

            else:

                positions = self.get_card_positions(column)

                for card_number in range(len(column)):

                    card = column[card_number]

                    selected = False

                    # Highlight the selected sequence
                    if (
                        self.selected is not None
                        and self.selected[0] == "tableau"
                        and self.selected[1] == column_number
                        and card_number >= self.selected[2]
                    ):
                        selected = True

                    self.draw_card(
                        card,
                        x,
                        positions[card_number],
                        selected
                    )

    # Draw the restart button
    def draw_restart_button(self):

        rectangle = (745, 700, 120, 40)

        pygame.draw.rect(
            self.screen,
            (40, 70, 150),
            rectangle,
            border_radius=6
        )

        self.draw_text("RESTART", 763, 708)

    # Draw the complete board
    def draw_board(self):

        self.screen.fill(GREEN)

        self.draw_stock_and_waste()

        self.draw_foundations()

        self.draw_tableau()

        self.draw_restart_button()

        if self.game.is_won():

            self.draw_text(
                "YOU WON!",
                390,
                650,
                GOLD
            )

        pygame.display.flip()

    # Handle a click on the stock
    def handle_stock_click(self):

        self.game.draw_card()

        self.selected = None

    # Handle a click on the waste pile
    def handle_waste_click(self):

        state = self.game.get_state()

        if len(state.waste) == 0:
            return

        self.selected = ("waste", None, None)

    # Handle a click on a foundation
    def handle_foundation_click(self, suit):

        state = self.game.get_state()

        # If nothing is selected, select the foundation card
        if self.selected is None:

            if len(state.foundations[suit]) > 0:

                self.selected = (
                    "foundation",
                    suit,
                    None
                )

            return

        source_type = self.selected[0]

        moved = False

        # Move waste card to foundation
        if source_type == "waste":

            moved = move_waste_to_foundation(state)

        # Move tableau card to foundation
        elif source_type == "tableau":

            column_number = self.selected[1]
            start_index = self.selected[2]

            column = state.tableau[column_number]

            # Only the top tableau card can enter a foundation
            if start_index == len(column) - 1:

                card = column[-1]

                if card.suit == suit:

                    moved = move_tableau_to_foundation(
                        state,
                        column_number
                    )

        if moved:
            self.selected = None

        else:
            # Allow selecting a different foundation
            if len(state.foundations[suit]) > 0:

                self.selected = (
                    "foundation",
                    suit,
                    None
                )

    # Handle a click on a tableau column
    def handle_tableau_click(self, column_number, mouse_y):

        state = self.game.get_state()

        destination = state.tableau[column_number]

        moved = False

        # Try moving the selected card or sequence
        if self.selected is not None:

            source_type = self.selected[0]

            # Move a waste card to tableau
            if source_type == "waste":

                moved = move_waste_to_tableau(
                    state,
                    column_number
                )

            # Move a tableau sequence
            elif source_type == "tableau":

                source_column = self.selected[1]
                start_index = self.selected[2]

                if source_column != column_number:

                    moved = move_tableau_sequence(
                        state,
                        source_column,
                        start_index,
                        column_number
                    )

            # Move a foundation card to tableau
            elif source_type == "foundation":

                suit = self.selected[1]

                moved = move_foundation_to_tableau(
                    state,
                    suit,
                    column_number
                )

            if moved:

                self.selected = None
                return

        # If a move was not completed, try selecting a card
        if len(destination) == 0:
            return

        positions = self.get_card_positions(destination)

        clicked_index = None

        # Find which visible card was clicked
        for index in range(len(destination) - 1, -1, -1):

            card_y = positions[index]

            if mouse_y >= card_y:

                clicked_index = index
                break

        if clicked_index is None:
            return

        clicked_card = destination[clicked_index]

        if clicked_card.face_up:

            self.selected = (
                "tableau",
                column_number,
                clicked_index
            )

    # Handle mouse clicks
    def handle_click(self, position):

        mouse_x, mouse_y = position

        # Restart button
        if 745 <= mouse_x <= 865 and 700 <= mouse_y <= 740:

            self.game = SolitaireGame()
            self.selected = None
            return

        # Stock pile
        if 35 <= mouse_x <= 115 and 35 <= mouse_y <= 145:

            self.handle_stock_click()
            return

        # Waste pile
        if 135 <= mouse_x <= 215 and 35 <= mouse_y <= 145:

            self.handle_waste_click()
            return

        # Foundation piles
        for index in range(4):

            x = 475 + index * 105

            if x <= mouse_x <= x + CARD_WIDTH:

                if 35 <= mouse_y <= 145:

                    self.handle_foundation_click(
                        SUITS[index]
                    )

                    return

        # Tableau columns
        for index in range(7):

            x = 35 + index * 120

            if x <= mouse_x <= x + CARD_WIDTH:

                if mouse_y >= 190:

                    self.handle_tableau_click(
                        index,
                        mouse_y
                    )

                    return

    # Main application loop
    def run(self):

        while self.running:

            for event in pygame.event.get():

                if event.type == pygame.QUIT:

                    self.running = False

                elif event.type == pygame.MOUSEBUTTONDOWN:

                    if event.button == 1:

                        self.handle_click(event.pos)

                elif event.type == pygame.KEYDOWN:

                    if event.key == pygame.K_r:

                        self.game = SolitaireGame()
                        self.selected = None

            self.draw_board()

            self.clock.tick(60)

        pygame.quit()


# Start the application
def run_game():

    application = SolitaireGUI()

    application.run()
