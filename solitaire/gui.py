
"""Improved graphical interface for Klondike Solitaire."""

import pygame
from collections import deque
from queue import Empty, Queue
from threading import Event, Thread

from solitaire.solvers import SOLVERS
from solitaire.solvers.measurement import measure

from solitaire.game import SolitaireGame

from solitaire.rules import (
    move_tableau_sequence,
    move_tableau_to_foundation,
    move_waste_to_tableau,
    move_waste_to_foundation,
    move_foundation_to_tableau,
    apply_move, get_legal_moves
)


# Window settings
BOARD_WIDTH = 900
WIDTH = 1195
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
        self.algorithm = "BFS"
        self.solver_status = "Ready"
        self.worker = None
        self.cancel_event = Event()
        self.solver_queue = Queue()
        self.solution = deque()
        self.measured = None
        self.auto_play = False
        self.next_play_at = 0
        self.played = 0
        self.solver_buttons = {
            "BFS": pygame.Rect(918, 92, 125, 38),
            "DFS": pygame.Rect(1050, 92, 125, 38),
            "A*": pygame.Rect(918, 138, 125, 38),
            "Greedy": pygame.Rect(1050, 138, 125, 38),
            "Solve": pygame.Rect(918, 205, 125, 42),
            "Stop": pygame.Rect(1050, 205, 125, 42),
            "Next move": pygame.Rect(918, 260, 125, 42),
            "Auto play": pygame.Rect(1050, 260, 125, 42),
        }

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
        # Keep unusually long tableau columns above the restart controls.
        spacing = sum(30 if card.face_up else 22 for card in column[:-1])
        scale = min(1.0, (650 - 190 - CARD_HEIGHT) / max(1, spacing))

        for card in column:

            positions.append(round(current_y))

            if card.face_up:
                current_y += 30 * scale
            else:
                current_y += 22 * scale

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
        self.draw_solver_panel()

        if self.game.is_won():

            self.draw_text(
                "YOU WON!",
                390,
                650,
                GOLD
            )

        pygame.display.flip()

    def draw_solver_panel(self):
        """Display controls and metrics without covering the playing board."""
        pygame.draw.rect(self.screen, (18, 53, 43), (BOARD_WIDTH, 0, WIDTH-BOARD_WIDTH, HEIGHT))
        self.draw_text("AI SOLVER", 918, 28)
        self.screen.blit(self.small_font.render("Choose a search algorithm", True, WHITE), (918, 64))
        for name, rect in self.solver_buttons.items():
            enabled = self.button_enabled(name)
            color = (40, 70, 150) if enabled else (56, 76, 70)
            if name == self.algorithm:
                color = (28, 110, 90)
            if name == "Auto play" and self.auto_play:
                color = (28, 110, 90)
            pygame.draw.rect(self.screen, color, rect, border_radius=6)
            if name == self.algorithm:
                pygame.draw.rect(self.screen, GOLD, rect, 2, border_radius=6)
            label = "Pause" if name == "Auto play" and self.auto_play else name
            image = self.small_font.render(label, True, WHITE if enabled else (170, 180, 175))
            self.screen.blit(image, image.get_rect(center=rect.center))

        def small(text, y, color=WHITE):
            self.screen.blit(self.small_font.render(text, True, color), (918, y))

        small("Limit: 5,000 states / 10 seconds", 324)
        small("Full-information search", 347)
        pygame.draw.line(self.screen, (90, 130, 110), (918, 381), (1175, 381))
        self.draw_text("RESULT", 918, 397)
        small("Status: " + self.solver_status, 432, GOLD)
        if self.measured is None:
            values = ["Runtime: —", "Peak Python memory: —", "States explored: —",
                      "States generated: —", "Solution moves: —", "Moves played: —"]
        else:
            r = self.measured.result
            values = [
                f"Runtime: {r.runtime_seconds:.3f} s",
                f"Peak Python memory: {self.measured.peak_memory_bytes / 2**20:.2f} MiB",
                f"States explored: {r.states_explored:,}",
                f"States generated: {r.states_generated:,}",
                f"Solution moves: {len(r.moves) if r.solved else '—'}",
                f"Moves played: {self.played}",
            ]
        for i, value in enumerate(values):
            small(value, 463 + i * 26)
        small("Board clicks clear the solution.", 650)
        small("A limit is not proof of no solution.", 675)
        small("Restart: R   |   Stop: Esc", 700)

    def button_enabled(self, name):
        busy = self.worker is not None
        if name in SOLVERS or name == "Solve":
            return not busy and not self.auto_play
        if name == "Stop":
            return busy or self.auto_play or bool(self.solution)
        return not busy and bool(self.solution)

    def clear_solution(self, status="Ready"):
        self.solution.clear()
        self.auto_play = False
        self.measured = None
        self.played = 0
        self.solver_status = status

    def restart(self):
        if self.worker is not None:
            self.stop_solver()
            return
        self.clear_solution()
        self.game = SolitaireGame()
        self.selected = None

    def start_solver(self):
        if self.worker is not None:
            return
        self.clear_solution("Searching...")
        self.selected = None
        self.cancel_event.clear()
        initial = self.game.get_state().copy()
        solver = SOLVERS[self.algorithm]

        def run_solver():
            try:
                result = measure(solver, initial, max_states=5000, time_limit=10.0,
                                 cancelled=self.cancel_event.is_set)
                self.solver_queue.put((result, None))
            except Exception as error:
                self.solver_queue.put((None, str(error)))

        self.worker = Thread(target=run_solver, daemon=True)
        self.worker.start()

    def stop_solver(self):
        if self.worker is not None:
            self.cancel_event.set()
            self.solver_status = "Stopping..."
        else:
            self.auto_play = False
            self.solution.clear()
            self.solver_status = "Stopped"

    def poll_solver(self):
        if self.worker is None:
            return
        try:
            measured, error = self.solver_queue.get_nowait()
        except Empty:
            return
        self.worker.join()
        self.worker = None
        if error:
            self.solver_status = "Solver error"
            print("Solver error:", error)
            return
        self.measured = measured
        result = measured.result
        if self.cancel_event.is_set():
            self.solver_status = "Cancelled"
            return
        self.solver_status = {
            "solved": "Solution found", "exhausted": "Search exhausted",
            "state_limit": "State limit reached", "time_limit": "Time limit reached",
            "cancelled": "Cancelled",
        }[result.status]
        if result.solved:
            self.solution.extend(result.moves)
            if self.game.is_won():
                self.solver_status = "Already won"

    def play_next_move(self):
        if self.worker is not None or not self.solution:
            return
        move = self.solution.popleft()
        state = self.game.get_state()
        if move not in get_legal_moves(state):
            self.clear_solution("Solution no longer valid")
            return
        self.game.state = apply_move(state, move)
        self.selected = None
        self.played += 1
        self.solver_status = "Playing solution"
        if not self.solution:
            self.auto_play = False
            self.solver_status = "Won!" if self.game.is_won() else "Incomplete solution"

    def handle_solver_click(self, position):
        for name, rect in self.solver_buttons.items():
            if not rect.collidepoint(position) or not self.button_enabled(name):
                continue
            if name in SOLVERS:
                if name != self.algorithm:
                    self.clear_solution()
                    self.algorithm = name
            elif name == "Solve":
                self.start_solver()
            elif name == "Stop":
                self.stop_solver()
            elif name == "Next move":
                self.auto_play = False
                self.play_next_move()
            elif name == "Auto play":
                self.auto_play = not self.auto_play
                self.next_play_at = pygame.time.get_ticks()
            break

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

            if state.waste and state.waste[-1].suit == suit:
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
        positions = self.get_card_positions(destination)
        bottom = (positions[-1] if positions else 190) + CARD_HEIGHT
        if not 190 <= mouse_y <= bottom:
            return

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
        if mouse_x >= BOARD_WIDTH:
            self.handle_solver_click(position)
            return

        # Restart button
        if 745 <= mouse_x <= 865 and 700 <= mouse_y <= 740:

            self.restart()
            return

        # Block manual board changes while the solver or playback is active.
        if self.worker is not None or self.auto_play:
            return
        if self.solution or self.measured is not None:
            self.clear_solution()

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

                        self.restart()
                    elif event.key == pygame.K_ESCAPE:
                        self.stop_solver()

            self.poll_solver()
            if self.auto_play and pygame.time.get_ticks() >= self.next_play_at:
                self.play_next_move()
                self.next_play_at = pygame.time.get_ticks() + 180
            self.draw_board()

            self.clock.tick(60)

        if self.worker is not None:
            self.cancel_event.set()
            self.worker.join()
        pygame.quit()


# Start the application
def run_game():

    application = SolitaireGUI()

    application.run()
