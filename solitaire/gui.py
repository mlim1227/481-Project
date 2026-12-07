"""Graphical interface for human and algorithm-played Klondike Solitaire."""

import threading
import pygame

from solitaire.game import SolitaireGame
from solitaire.rules import (
    move_tableau_sequence,
    move_tableau_to_foundation,
    move_waste_to_tableau,
    move_waste_to_foundation,
    move_foundation_to_tableau,
    apply_move,
)

from solitaire.solvers.bfs import solve as solve_bfs
from solitaire.solvers.dfs import solve as solve_dfs
from solitaire.solvers.astar import solve as solve_astar
from solitaire.solvers.greedy import solve as solve_greedy


WIDTH = 900
HEIGHT = 760

CARD_WIDTH = 80
CARD_HEIGHT = 110

GREEN = (30, 110, 70)
WHITE = (255, 255, 255)
RED = (210, 30, 30)
BLACK = (20, 20, 20)
GOLD = (255, 210, 40)
BLUE = (40, 70, 150)
LIGHT_GREEN = (190, 225, 195)

SUITS = ["Hearts", "Diamonds", "Clubs", "Spades"]

SUIT_SYMBOLS = {
    "Hearts": "♥",
    "Diamonds": "♦",
    "Clubs": "♣",
    "Spades": "♠"
}

SOLVERS = {
    "bfs": solve_bfs,
    "dfs": solve_dfs,
    "astar": solve_astar,
    "greedy": solve_greedy
}

ALGORITHM_NAMES = {
    "bfs": "Breadth-First Search",
    "dfs": "Depth-First Search",
    "astar": "A* Search",
    "greedy": "Greedy Best-First Search"
}


class SolitaireGUI:

    def __init__(self, mode="human", seed=None):

        pygame.init()

        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Solitaire Solver")

        self.clock = pygame.time.Clock()

        self.font = pygame.font.SysFont("Arial", 22)
        self.small_font = pygame.font.SysFont("Arial", 16)
        self.card_font = pygame.font.SysFont("Arial", 16, bold=True)
        self.title_font = pygame.font.SysFont("Arial", 24, bold=True)
        self.corner_font = pygame.font.SysFont("Arial", 17, bold=True)
        self.center_suit_font = pygame.font.SysFont("DejaVu Sans", 43)
        self.back_font = pygame.font.SysFont("Arial", 20, bold=True)

        self.mode = mode
        self.seed = seed

        self.game = SolitaireGame(seed=seed)
        self.selected = None

        self.running = True
        self.return_to_menu = False

        # Algorithm playback state.
        self.solver_result = None
        self.solver_done = False
        self.searching = False

        self.solution = []
        self.playback_index = 0
        self.playing = True

        self.playback_delay = 700
        self.last_playback_time = 0

        self.search_thread = None
        self.search_generation = 0

        if self.mode != "human":
            self.start_solver()

    def draw_text(self, text, x, y, color=WHITE, font=None):
        font = font or self.font
        image = font.render(str(text), True, color)
        self.screen.blit(image, (x, y))

    def draw_button(self, text, rectangle, color=BLUE):
        pygame.draw.rect(
            self.screen,
            color,
            rectangle,
            border_radius=6
        )

        pygame.draw.rect(
            self.screen,
            WHITE,
            rectangle,
            width=1,
            border_radius=6
        )

        image = self.small_font.render(text, True, WHITE)
        image_rect = image.get_rect(center=rectangle.center)
        self.screen.blit(image, image_rect)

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

    
    def draw_card(self, card, x, y, selected=False):

        rectangle = pygame.Rect(x, y, CARD_WIDTH, CARD_HEIGHT)

        if card.face_up:

            # Card background
            pygame.draw.rect(
                self.screen,
                (245, 245, 240),
                rectangle,
                border_radius=7
            )

            # Outer border
            pygame.draw.rect(
                self.screen,
                (35, 35, 35),
                rectangle,
                1,
                border_radius=7
            )

            color = RED if card.color == "red" else BLACK
            symbol = SUIT_SYMBOLS[card.suit]

            rank_labels = {
                "Ace": "A",
                "Jack": "J",
                "Queen": "Q",
                "King": "K"
            }

            rank = rank_labels.get(card.rank, str(card.rank))

            # Top-left rank
            self.draw_text(
                rank,
                x + 6,
                y + 4,
                color,
                self.corner_font
            )

            # Top-left suit
            suit_image = self.corner_font.render(symbol, True, color)
            self.screen.blit(suit_image, (x + 6, y + 22))

            # Center suit symbol
            center_image = self.center_suit_font.render(
                symbol,
                True,
                color
            )

            center_rect = center_image.get_rect(
                center=(x + CARD_WIDTH // 2, y + CARD_HEIGHT // 2 + 3)
            )

            self.screen.blit(center_image, center_rect)

            # Bottom-right rank and suit, rotated 180 degrees
            bottom_rank = self.corner_font.render(rank, True, color)
            bottom_suit = self.corner_font.render(symbol, True, color)

            bottom_rank = pygame.transform.rotate(bottom_rank, 180)
            bottom_suit = pygame.transform.rotate(bottom_suit, 180)

            self.screen.blit(
                bottom_rank,
                (x + CARD_WIDTH - bottom_rank.get_width() - 6,
                y + CARD_HEIGHT - bottom_rank.get_height() - 4)
            )

            self.screen.blit(
                bottom_suit,
                (x + CARD_WIDTH - bottom_suit.get_width() - 6,
                y + CARD_HEIGHT - bottom_suit.get_height() - 22)
            )

        else:

            # Card back
            pygame.draw.rect(
                self.screen,
                (35, 65, 145),
                rectangle,
                border_radius=7
            )

            pygame.draw.rect(
                self.screen,
                WHITE,
                rectangle,
                2,
                border_radius=7
            )

            # Inner decorative border
            inner_rect = pygame.Rect(
                x + 5,
                y + 5,
                CARD_WIDTH - 10,
                CARD_HEIGHT - 10
            )

            pygame.draw.rect(
                self.screen,
                (180, 195, 235),
                inner_rect,
                1,
                border_radius=5
            )

            self.draw_text(
                "SOL",
                x + 22,
                y + 43,
                WHITE,
                self.back_font
            )

        # Selection highlight
        if selected:

            pygame.draw.rect(
                self.screen,
                GOLD,
                rectangle,
                4,
                border_radius=7
            )


    def draw_stock_and_waste(self):

        state = self.game.get_state()

        stock_x = 35
        waste_x = 135
        top_y = 35

        if state.stock:
            self.draw_card(state.stock[-1], stock_x, top_y)
        else:
            self.draw_empty_slot(stock_x, top_y)

        if state.waste:

            selected = (
                self.selected is not None
                and self.selected[0] == "waste"
            )

            self.draw_card(
                state.waste[-1],
                waste_x,
                top_y,
                selected
            )
        else:
            self.draw_empty_slot(waste_x, top_y)

        self.draw_text("STOCK", stock_x, 150)
        self.draw_text("WASTE", waste_x, 150)

    def draw_foundations(self):

        state = self.game.get_state()

        for index, suit in enumerate(SUITS):

            x = 475 + index * 105
            y = 35

            foundation = state.foundations[suit]

            selected = (
                self.selected is not None
                and self.selected[0] == "foundation"
                and self.selected[1] == suit
            )

            if foundation:
                self.draw_card(foundation[-1], x, y, selected)
            else:

                self.draw_empty_slot(x, y, selected)

                symbol = SUIT_SYMBOLS[suit]
                color = RED if suit in ["Hearts", "Diamonds"] else BLACK

                self.draw_text(symbol, x + 29, y + 38, color)

            self.draw_text(suit[:4], x + 10, 150)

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

    def draw_tableau(self):

        state = self.game.get_state()

        for column_number in range(7):

            column = state.tableau[column_number]
            x = 35 + column_number * 120

            if not column:
                self.draw_empty_slot(x, 190)
                continue

            positions = self.get_card_positions(column)

            for card_number, card in enumerate(column):

                selected = (
                    self.selected is not None
                    and self.selected[0] == "tableau"
                    and self.selected[1] == column_number
                    and card_number >= self.selected[2]
                )

                self.draw_card(
                    card,
                    x,
                    positions[card_number],
                    selected
                )

    def draw_game_controls(self):

        self.draw_button(
            "BACK TO MENU",
            pygame.Rect(25, 700, 125, 40)
        )

        self.draw_button(
            "RESTART",
            pygame.Rect(165, 700, 110, 40)
        )

        if self.mode == "human":
            return

        if self.searching:
            self.draw_text(
                f"Running {ALGORITHM_NAMES[self.mode]}...",
                315,
                630,
                GOLD
            )
            return

        if self.solver_done and self.solver_result:

            if self.solver_result["solved"]:

                self.draw_text(
                    f"Move: {self.playback_index}/{len(self.solution)}",
                    315,
                    610,
                    WHITE
                )

                self.draw_text(
                    f"Speed: {self.playback_delay} ms per move",
                    315,
                    635,
                    LIGHT_GREEN,
                    self.small_font
                )

                self.draw_button(
                    "PAUSE" if self.playing else "PLAY",
                    pygame.Rect(315, 680, 90, 40)
                )

                self.draw_button(
                    "STEP",
                    pygame.Rect(420, 680, 75, 40)
                )

                self.draw_button(
                    "SPEED +",
                    pygame.Rect(510, 680, 90, 40)
                )

                self.draw_button(
                    "SPEED -",
                    pygame.Rect(615, 680, 90, 40)
                )

            else:
                self.draw_text(
                    "No solution found within the search limits.",
                    315,
                    630,
                    GOLD
                )

    
    def draw_solver_results(self):

        if self.mode == "human" or not self.solver_done:
            return

        if not self.solver_result:
            return

        result = self.solver_result

        self.draw_text(
            f"Algorithm: {result['algorithm']}",
            35,
            555,
            WHITE,
            self.small_font
        )

        self.draw_text(
            f"States explored: {result['states_explored']:,}",
            35,
            580,
            WHITE,
            self.small_font
        )

        self.draw_text(
            f"Runtime: {result['runtime']:.3f} seconds",
            35,
            605,
            WHITE,
            self.small_font
        )

        status = "Solved" if result["solved"] else "Not Solved"

        self.draw_text(
            f"Result: {status}",
            35,
            630,
            LIGHT_GREEN if result["solved"] else GOLD,
            self.small_font
        )

        if result["solved"] and self.playback_index == len(self.solution):
            self.draw_text(
                "SOLUTION PLAYBACK COMPLETE",
                315,
                555,
                GOLD,
                self.small_font
            )


    def draw_board(self):

        self.screen.fill(GREEN)

        if self.mode != "human":
            self.draw_text(
                ALGORITHM_NAMES[self.mode],
                350,
                10,
                GOLD,
                self.title_font
            )

        self.draw_stock_and_waste()
        self.draw_foundations()
        self.draw_tableau()

        self.draw_game_controls()
        self.draw_solver_results()

        if self.game.is_won():
            self.draw_text("YOU WON!", 390, 520, GOLD)

        pygame.display.flip()

    # ---------------------------------------------------------
    # Algorithm execution and playback
    # ---------------------------------------------------------

    def start_solver(self):

        solver = SOLVERS[self.mode]

        self.search_generation += 1
        generation = self.search_generation

        starting_state = self.game.get_state().copy()

        self.searching = True
        self.solver_done = False
        self.solver_result = None

        self.solution = []
        self.playback_index = 0
        self.playing = True

        def worker():

            result = solver(starting_state)

            # Only accept results from the current search.
            if generation == self.search_generation:
                self.solver_result = result
                self.solution = result["solution"]
                self.solver_done = True
                self.searching = False
                self.last_playback_time = pygame.time.get_ticks()

        self.search_thread = threading.Thread(
            target=worker,
            daemon=True
        )

        self.search_thread.start()

    def advance_playback(self):

        if not self.solver_done:
            return

        if self.playback_index >= len(self.solution):
            self.playing = False
            return

        move = self.solution[self.playback_index]

        # apply_move returns a new state, leaving the old state unchanged.
        new_state = apply_move(
            self.game.get_state(),
            move
        )

        self.game.state = new_state

        self.playback_index += 1

        if self.playback_index >= len(self.solution):
            self.playing = False

    def update_playback(self):

        if not self.playing or not self.solver_done:
            return

        current_time = pygame.time.get_ticks()

        if current_time - self.last_playback_time >= self.playback_delay:

            self.advance_playback()
            self.last_playback_time = current_time

    # ---------------------------------------------------------
    # Human gameplay
    # ---------------------------------------------------------

    def handle_stock_click(self):

        self.game.draw_card()
        self.selected = None

    def handle_waste_click(self):

        state = self.game.get_state()

        if not state.waste:
            return

        self.selected = ("waste", None, None)

    def handle_foundation_click(self, suit):

        state = self.game.get_state()

        if self.selected is None:

            if state.foundations[suit]:
                self.selected = ("foundation", suit, None)

            return

        source_type = self.selected[0]
        moved = False

        if source_type == "waste":
            moved = move_waste_to_foundation(state)

        elif source_type == "tableau":

            column_number = self.selected[1]
            start_index = self.selected[2]

            column = state.tableau[column_number]

            if start_index == len(column) - 1:

                card = column[-1]

                if card.suit == suit:
                    moved = move_tableau_to_foundation(
                        state,
                        column_number
                    )

        if moved:
            self.selected = None

        elif state.foundations[suit]:
            self.selected = ("foundation", suit, None)

    def handle_tableau_click(self, column_number, mouse_y):

        state = self.game.get_state()
        destination = state.tableau[column_number]

        moved = False

        if self.selected is not None:

            source_type = self.selected[0]

            if source_type == "waste":

                moved = move_waste_to_tableau(
                    state,
                    column_number
                )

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

        if not destination:
            return

        positions = self.get_card_positions(destination)
        clicked_index = None

        for index in range(len(destination) - 1, -1, -1):

            if mouse_y >= positions[index]:
                clicked_index = index
                break

        if clicked_index is None:
            return

        if destination[clicked_index].face_up:
            self.selected = (
                "tableau",
                column_number,
                clicked_index
            )

    def handle_human_click(self, position):

        mouse_x, mouse_y = position

        if 35 <= mouse_x <= 150 and 35 <= mouse_y <= 145:
            self.handle_stock_click()
            return

        if 135 <= mouse_x <= 215 and 35 <= mouse_y <= 145:
            self.handle_waste_click()
            return

        for index, suit in enumerate(SUITS):

            x = 475 + index * 105

            if x <= mouse_x <= x + CARD_WIDTH and 35 <= mouse_y <= 145:
                self.handle_foundation_click(suit)
                return

        for index in range(7):

            x = 35 + index * 120

            if x <= mouse_x <= x + CARD_WIDTH and mouse_y >= 190:
                self.handle_tableau_click(index, mouse_y)
                return

    # ---------------------------------------------------------
    # Button handling
    # ---------------------------------------------------------

    def handle_click(self, position):

        mouse_x, mouse_y = position

        # Back to menu.
        if 25 <= mouse_x <= 150 and 700 <= mouse_y <= 740:
            self.return_to_menu = True
            self.running = False
            return

        # Restart.
        if 165 <= mouse_x <= 275 and 700 <= mouse_y <= 740:

            self.game = SolitaireGame(seed=self.seed)
            self.selected = None

            if self.mode != "human":
                self.start_solver()

            return

        if self.mode == "human":
            self.handle_human_click(position)
            return

        if not self.solver_done or not self.solver_result:
            return

        if not self.solver_result["solved"]:
            return

        if 315 <= mouse_x <= 405 and 680 <= mouse_y <= 720:
            self.playing = not self.playing
            self.last_playback_time = pygame.time.get_ticks()

        elif 420 <= mouse_x <= 495 and 680 <= mouse_y <= 720:
            self.playing = False
            self.advance_playback()
            self.last_playback_time = pygame.time.get_ticks()

        elif 510 <= mouse_x <= 600 and 680 <= mouse_y <= 720:
            self.playback_delay = max(100, self.playback_delay - 100)

        elif 615 <= mouse_x <= 705 and 680 <= mouse_y <= 720:
            self.playback_delay = min(2000, self.playback_delay + 100)

    # ---------------------------------------------------------
    # Main application loop
    # ---------------------------------------------------------

    def run(self):

        while self.running:

            for event in pygame.event.get():

                if event.type == pygame.QUIT:
                    self.running = False

                elif event.type == pygame.MOUSEBUTTONDOWN:

                    if event.button == 1:
                        self.handle_click(event.pos)

                elif event.type == pygame.KEYDOWN:

                    if event.key == pygame.K_ESCAPE:
                        self.return_to_menu = True
                        self.running = False

                    elif event.key == pygame.K_SPACE and self.mode != "human":
                        if self.solver_done:
                            self.playing = not self.playing

                    elif event.key == pygame.K_RIGHT and self.mode != "human":
                        if self.solver_done:
                            self.playing = False
                            self.advance_playback()

                    elif event.key == pygame.K_r:
                        self.game = SolitaireGame(seed=self.seed)
                        self.selected = None

                        if self.mode != "human":
                            self.start_solver()

            self.update_playback()
            self.draw_board()
            self.clock.tick(60)

        return "menu" if self.return_to_menu else None


def run_game(mode="human", seed=None):

    application = SolitaireGUI(mode=mode, seed=seed)
    return application.run()

