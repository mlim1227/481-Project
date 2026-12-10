"""Graphical interface for human and algorithm-played Klondike Solitaire."""

import threading
import secrets
from queue import SimpleQueue, Empty
import pygame

from solitaire.analysis_view import (SearchObserver, playback_candidates,
                                     frontier_label)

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
ANALYSIS_WIDTH = 420
PAGE_SIZE = 8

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
        self.seed = seed if seed is not None else secrets.randbelow(2**32)

        self.game = SolitaireGame(seed=self.seed)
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
        self.search_results = SimpleQueue()
        self.state_budget = 50000
        self.depth_budget = "default"
        self.solver_buttons = {
            name: pygame.Rect(300 + i * 86, 655, 80, 33)
            for i, name in enumerate(("dfs", "bfs", "astar", "greedy"))
        }
        self.manual_button = pygame.Rect(650, 655, 225, 33)
        self.budget_button = pygame.Rect(25, 655, 130, 33)
        self.depth_button = pygame.Rect(160, 655, 130, 33)

        self.analysis_open = False
        self.analysis_mode = "playback"
        self.analysis_list = "moves"
        self.analysis_page = 0
        self.analysis_preview = None
        self.analysis_cache_key = None
        self.analysis_cache_rows = []
        self.observer = None
        self.live_paused = False
        self.live_delay = 0.35
        self.analysis_button = pygame.Rect(730, 700, 145, 40)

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

        state = self.display_state()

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

        state = self.display_state()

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

        state = self.display_state()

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
        self.draw_button("NORMAL VIEW" if self.analysis_open else "ANALYSIS VIEW",
                         self.analysis_button)

        self.draw_button(
            "BACK TO MENU",
            pygame.Rect(25, 700, 125, 40)
        )

        self.draw_button(
            "RESTART",
            pygame.Rect(165, 700, 110, 40),
            (80, 100, 90) if self.searching else BLUE
        )

        # Controls always use the current board, never a new deal.
        disabled = (80, 100, 90)
        color = disabled if self.searching else BLUE
        self.draw_button(f"States: {self.state_budget:,}", self.budget_button, color)
        depth_label = self.depth_budget if self.depth_budget != "default" else "Auto"
        self.draw_button(f"Depth: {depth_label}", self.depth_button, color)
        for name, rect in self.solver_buttons.items():
            label = {"dfs": "DFS", "bfs": "BFS", "astar": "A*", "greedy": "Greedy"}[name]
            self.draw_button(label, rect, color)
        self.draw_button("RESUME MANUAL PLAY", self.manual_button, color)

        if self.searching:
            self.draw_text(f"Searching current board: {ALGORITHM_NAMES[self.mode]}...",
                           315, 630, GOLD, self.small_font)
            return
        if self.mode == "human":
            self.draw_text("Choose a solver to finish the current board.",
                           315, 630, LIGHT_GREEN, self.small_font)
            return
        if self.solver_done and self.solver_result and self.solver_result["solved"]:
            self.draw_text(f"Move: {self.playback_index}/{len(self.solution)} | "
                           f"{self.playback_delay} ms/move", 315, 630, WHITE, self.small_font)
            for label, rect in ([] if self.is_live_view() else [
                ("PAUSE" if self.playing else "PLAY", (315, 700, 90, 40)),
                ("STEP", (420, 700, 75, 40)),
                ("SPEED +", (510, 700, 90, 40)),
                ("SPEED -", (615, 700, 90, 40)),
            ]):
                self.draw_button(label, pygame.Rect(*rect))
        elif self.solver_done and self.solver_result:
            reason = self.solver_result.get("reason")
            message = {
                "max_states": "State budget reached; board preserved.",
                "max_depth": "Depth limit reached; board preserved.",
                "frontier_exhausted": "Search frontier exhausted within settings.",
                "error": "Solver error; board preserved.",
            }.get(reason, "No solution found; board preserved.")
            self.draw_text(message, 315, 630, GOLD, self.small_font)
            if reason == "error":
                self.draw_text(str(self.solver_result.get("error", ""))[:65],
                               315, 605, GOLD, self.small_font)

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
        # Use one consistent snapshot for the entire render, even if the worker advances.
        self.render_frame = self.observer.snapshot() if self.observer else None
        self.draw_text(f"Seed: {self.seed}", 25, 10, LIGHT_GREEN, self.small_font)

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

        if self.display_state().is_won():
            self.draw_text("GOAL STATE" if self.is_live_view() else "YOU WON!", 390, 520, GOLD)

        if self.analysis_open:
            self.draw_analysis_panel()
        pygame.display.flip()

    def is_live_view(self):
        return self.analysis_open and self.analysis_mode == "live"

    def display_state(self):
        frame = getattr(self, "render_frame", None)
        if self.is_live_view() and frame:
            if self.analysis_preview and self.analysis_preview[0] == frame.visit:
                index = self.analysis_preview[1]
                if index < len(frame.frontier):
                    return frontier_label(frame.algorithm, frame.frontier[index])[0]
            return frame.state
        return self.game.get_state()

    def set_analysis_mode(self, mode):
        self.analysis_mode = mode
        self.analysis_list = "moves"
        self.analysis_page = 0
        self.analysis_preview = None
        if self.observer:
            self.observer.configure(enabled=self.is_live_view(), paused=self.live_paused,
                                    delay=self.live_delay)
        if self.is_live_view():
            self.playing = False

    def toggle_analysis(self):
        self.analysis_open = not self.analysis_open
        self.screen = pygame.display.set_mode((WIDTH + (ANALYSIS_WIDTH if self.analysis_open else 0), HEIGHT))
        if self.analysis_open:
            self.set_analysis_mode("live" if self.searching else "playback")
        elif self.observer:
            self.observer.configure(enabled=False)
        self.analysis_preview = None

    def toggle_live_pause(self):
        self.live_paused = not self.live_paused
        if self.observer:
            self.observer.configure(paused=self.live_paused)

    def step_live(self):
        self.live_paused = True
        self.analysis_preview = None
        if self.observer:
            self.observer.configure(step=True)

    def panel_rect(self, x, y, w, h):
        return pygame.Rect(WIDTH + x, y, w, h)

    def panel_text(self, message, x, y, color=WHITE, font=None):
        # Truncate within the sidebar rather than drawing outside the window.
        font = font or self.small_font
        message = str(message)
        while message and font.size(message)[0] > ANALYSIS_WIDTH - x - 12:
            message = message[:-1]
        self.draw_text(message, WIDTH + x, y, color, font)

    def panel_button(self, label, x, y, w, h=30, active=False):
        self.draw_button(label, self.panel_rect(x, y, w, h),
                         (28, 115, 75) if active else BLUE)

    def playback_rows(self):
        state = self.game.get_state()
        next_move = self.solution[self.playback_index] if self.playback_index < len(self.solution) else None
        key = (self.mode, state.get_key(), self.playback_index, str(next_move))
        if key != self.analysis_cache_key:
            self.analysis_cache_rows = playback_candidates(self.mode, state, self.playback_index, next_move)
            self.analysis_cache_key = key
        return self.analysis_cache_rows

    def panel_count(self, frame):
        if self.is_live_view():
            if frame is None:
                return 0
            return len(frame.frontier) if self.analysis_list == "frontier" else len(frame.rows)
        return len(self.playback_rows())

    def draw_analysis_panel(self):
        pygame.draw.rect(self.screen, (20, 38, 34), self.panel_rect(0, 0, ANALYSIS_WIDTH, HEIGHT))
        self.panel_text("AI Search Inspector", 14, 12, GOLD, self.title_font)
        self.panel_button("Solution / board", 12, 46, 192, active=not self.is_live_view())
        self.panel_button("Live search", 212, 46, 196, active=self.is_live_view())
        frame = getattr(self, "render_frame", None)
        live = self.is_live_view()
        if live:
            self.panel_button("Resume" if self.live_paused else "Pause", 12, 84, 118)
            self.panel_button("Step expansion", 136, 84, 132)
            self.panel_button(f"Delay {self.live_delay:.2f}s", 274, 84, 134)
            self.panel_text("Simulated board; your real game is unchanged.", 14, 122, LIGHT_GREEN)
            if frame:
                self.panel_text(f"Visit {frame.visit:,} | Depth {frame.depth} | Frontier {len(frame.frontier):,}", 14, 146)
                self.panel_text(frame.note + f" | Observed duplicates: {frame.skipped:,}", 14, 166)
                self.panel_text(frame.branch, 14, 186, GOLD)
                if self.analysis_preview and self.analysis_preview[0] == frame.visit:
                    self.panel_text(f"Board preview: pending #{self.analysis_preview[1]+1}", 14, 206, GOLD)
                else:
                    self.panel_text("Board: last examined state", 14, 206, LIGHT_GREEN)
            else:
                self.panel_text("No live expansions captured yet.", 14, 146, GOLD)
                self.panel_text("Choose a solver while this tab is open.", 14, 166)
                self.panel_text("Close inspector to search at normal speed.", 14, 186)
            if not self.searching:
                self.panel_text("Search ended / inactive. Start a solver to inspect.", 14, 226, GOLD)
            else:
                self.panel_text("Search slowed for inspection; timing includes waits.", 14, 226)
            self.panel_button("Candidate moves", 12, 252, 192, active=self.analysis_list == "moves")
            self.panel_button("Pending frontier", 212, 252, 196, active=self.analysis_list == "frontier")
        else:
            self.panel_text("Legal moves on the actual game board", 14, 90, LIGHT_GREEN)
            self.panel_text(f"Mode: {ALGORITHM_NAMES.get(self.mode, 'Human Player')}", 14, 112)
            self.panel_text(f"Playback step: {self.playback_index}/{len(self.solution)}", 14, 134)
            self.panel_text("Scores evaluate local successors only.", 14, 158)
            self.panel_text("NEXT marks the planned move, not necessarily", 14, 180)
            self.panel_text("the best local score. BFS has no heuristic.", 14, 200)
            self.panel_text("Use existing Pause / Step / Speed controls.", 14, 226, GOLD)
            self.panel_text("Candidate moves | Lower score preferred", 14, 262)
        total = self.panel_count(frame)
        self.analysis_page = min(self.analysis_page, max(0, (total - 1) // PAGE_SIZE))
        offset = self.analysis_page * PAGE_SIZE
        for i in range(min(PAGE_SIZE, max(0, total - offset))):
            index = offset + i
            y = 293 + i * 49
            rect = self.panel_rect(12, y, 396, 45)
            if live and self.analysis_list == "frontier":
                state, desc = frontier_label(frame.algorithm, frame.frontier[index])
                selected = self.analysis_preview == (frame.visit, index)
                pygame.draw.rect(self.screen, (40, 85, 65) if selected else (35, 55, 49), rect, border_radius=5)
                self.panel_text(f"#{index+1:,}  {desc}", 20, y+3)
                self.panel_text("Click to preview (includes pending stale entries)", 20, y+24, LIGHT_GREEN)
            else:
                row = frame.rows[index] if live else self.playback_rows()[index]
                _, label, score, detail, outcome = row
                selected = outcome == 'NEXT IN SOLUTION'
                pygame.draw.rect(self.screen, (40, 85, 65) if selected else (35, 55, 49), rect, border_radius=5)
                self.panel_text(f"{index+1}. {label} | {score}", 20, y+3, GOLD if selected else WHITE)
                color = (242, 165, 150) if outcome == 'duplicate' else LIGHT_GREEN
                self.panel_text(f"{outcome}: {detail}", 20, y+24, color)
        if not total:
            self.panel_text("No entries to display.", 20, 310)
        self.panel_button("Previous", 12, 700, 100)
        self.panel_button("Next page", 308, 700, 100)
        pages = max(1, (total + PAGE_SIZE - 1) // PAGE_SIZE)
        self.panel_text(f"Page {self.analysis_page+1}/{pages} ({total:,} entries)", 120, 707)
        self.panel_text("A: toggle inspector | Space: pause | Right: step", 14, 738, LIGHT_GREEN)

    def handle_analysis_click(self, position):
        x, y = position[0] - WIDTH, position[1]
        if 46 <= y < 76:
            self.set_analysis_mode("playback" if x < 210 else "live")
        elif self.is_live_view() and 84 <= y < 114:
            if x < 136:
                self.toggle_live_pause()
            elif x < 274:
                self.step_live()
            else:
                delays = (0.05, 0.15, 0.35, 0.75)
                self.live_delay = delays[(delays.index(self.live_delay) + 1) % len(delays)]
                if self.observer:
                    self.observer.configure(delay=self.live_delay)
        elif self.is_live_view() and 252 <= y < 282:
            self.analysis_list = "moves" if x < 210 else "frontier"
            self.analysis_page = 0
            self.analysis_preview = None
        elif 700 <= y < 730:
            if x < 112:
                self.analysis_page = max(0, self.analysis_page - 1)
            elif x >= 308:
                self.analysis_page += 1
        elif self.is_live_view() and self.analysis_list == "frontier" and 293 <= y < 685:
            frame = getattr(self, "render_frame", None)
            index = self.analysis_page * PAGE_SIZE + (y - 293) // 49
            if frame and index < len(frame.frontier):
                self.analysis_preview = (frame.visit, index)
                if not self.live_paused:
                    self.toggle_live_pause()

    # ---------------------------------------------------------
    # Algorithm execution and playback
    # ---------------------------------------------------------

    def start_solver(self):

        if self.searching or self.mode not in SOLVERS:
            return
        solver = SOLVERS[self.mode]
        self.selected = None
        max_states = self.state_budget
        max_depth = self.depth_budget
        if max_depth == "default":
            max_depth = 300 if self.mode in ("dfs", "greedy") else None

        self.search_generation += 1
        generation = self.search_generation

        starting_state = self.game.get_state().copy()
        if self.observer:
            self.observer.close()
        observer = SearchObserver(self.mode, enabled=self.analysis_open and self.analysis_mode == "live")
        self.observer = observer
        observer.configure(paused=self.live_paused, delay=self.live_delay)
        self.analysis_page = 0
        self.analysis_preview = None

        self.searching = True
        self.solver_done = False
        self.solver_result = None

        self.solution = []
        self.playback_index = 0
        self.playing = True

        def worker():
            try:
                result = solver(starting_state, max_states=max_states, max_depth=max_depth, observer=observer)
            except Exception as exc:
                result = {"algorithm": self_mode, "solved": False,
                          "solution": [], "states_explored": 0, "runtime": 0.0,
                          "reason": "error", "error": str(exc)}
            self.search_results.put((generation, result))

        self_mode = ALGORITHM_NAMES[self.mode]
        self.search_thread = threading.Thread(target=worker, daemon=True)
        self.search_thread.start()

    def poll_solver(self):
        # Apply worker results only on the GUI thread.
        while True:
            try:
                generation, result = self.search_results.get_nowait()
            except Empty:
                return
            if generation != self.search_generation:
                continue
            self.solver_result = result
            self.solution = result["solution"] if result["solved"] else []
            self.solver_done = True
            self.searching = False
            self.playing = result["solved"] and not self.is_live_view()
            self.last_playback_time = pygame.time.get_ticks()

    def resume_manual(self):
        if self.searching:
            return
        self.mode = "human"
        self.set_analysis_mode("playback")
        self.selected = None
        self.playing = False
        self.solver_done = False
        self.solver_result = None
        self.solution = []
        self.playback_index = 0

    def restart(self):
        if self.searching:
            return
        self.game = SolitaireGame(seed=self.seed)
        self.selected = None
        if self.mode != "human":
            self.start_solver()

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

        if self.is_live_view() or not self.playing or not self.solver_done:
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

        if 35 <= mouse_x <= 115 and 35 <= mouse_y <= 145:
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

        if self.analysis_button.collidepoint(position):
            self.toggle_analysis()
            return
        if self.analysis_open and mouse_x >= WIDTH:
            self.handle_analysis_click(position)
            return
        if self.searching:
            return
        if 165 <= mouse_x <= 275 and 700 <= mouse_y <= 740:
            self.restart()
            return
        if self.budget_button.collidepoint(position):
            choices = (1000, 10000, 50000, 100000)
            self.state_budget = choices[(choices.index(self.state_budget) + 1) % len(choices)]
            return
        if self.depth_button.collidepoint(position):
            choices = ("default", 100, 300, 500)
            self.depth_budget = choices[(choices.index(self.depth_budget) + 1) % len(choices)]
            return
        if self.manual_button.collidepoint(position):
            self.resume_manual()
            return
        for name, rect in self.solver_buttons.items():
            if rect.collidepoint(position):
                self.mode = name
                self.start_solver()
                return
        if self.is_live_view():
            return
        if self.mode == "human":
            if mouse_y < 655:
                self.handle_human_click(position)
            return

        if not self.solver_done or not self.solver_result:
            return

        if not self.solver_result["solved"]:
            return

        if 315 <= mouse_x <= 405 and 700 <= mouse_y <= 740:
            self.playing = not self.playing
            self.last_playback_time = pygame.time.get_ticks()

        elif 420 <= mouse_x <= 495 and 700 <= mouse_y <= 740:
            self.playing = False
            self.advance_playback()
            self.last_playback_time = pygame.time.get_ticks()

        elif 510 <= mouse_x <= 600 and 700 <= mouse_y <= 740:
            self.playback_delay = max(100, self.playback_delay - 100)

        elif 615 <= mouse_x <= 705 and 700 <= mouse_y <= 740:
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

                    elif event.key == pygame.K_a:
                        self.toggle_analysis()

                    elif event.key == pygame.K_SPACE and self.is_live_view():
                        self.toggle_live_pause()

                    elif event.key == pygame.K_RIGHT and self.is_live_view():
                        self.step_live()

                    elif event.key == pygame.K_SPACE and self.mode != "human":
                        if self.solver_done:
                            self.playing = not self.playing

                    elif event.key == pygame.K_RIGHT and self.mode != "human":
                        if self.solver_done:
                            self.playing = False
                            self.advance_playback()

                    elif event.key == pygame.K_r:
                        self.restart()

            self.poll_solver()
            self.update_playback()
            self.draw_board()
            self.clock.tick(60)

        if self.observer:
            self.observer.close()
        return "menu" if self.return_to_menu else None


def run_game(mode="human", seed=None):

    application = SolitaireGUI(mode=mode, seed=seed)
    return application.run()

