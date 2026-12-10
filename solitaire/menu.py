"""Starting menu for the Klondike Solitaire application."""

import secrets
import pygame


WIDTH = 900
HEIGHT = 760

BACKGROUND = (30, 110, 70)
PANEL = (20, 85, 55)
BUTTON = (40, 70, 150)
BUTTON_HOVER = (65, 105, 190)
WHITE = (255, 255, 255)
GOLD = (255, 210, 40)
LIGHT_GREEN = (190, 225, 195)


class SolitaireMenu:

    def __init__(self, screen=None, seed=42):
        pygame.init()

        self.screen = screen or pygame.display.set_mode(
            (WIDTH, HEIGHT)
        )

        pygame.display.set_caption("Solitaire Solver")

        self.clock = pygame.time.Clock()

        self.title_font = pygame.font.SysFont("Arial", 48, bold=True)
        self.subtitle_font = pygame.font.SysFont("Arial", 21)
        self.button_font = pygame.font.SysFont("Arial", 24, bold=True)
        self.description_font = pygame.font.SysFont("Arial", 15)

        self.running = True
        self.selected_mode = None
        self.seed_text = str(seed)
        self.replace_seed = True
        self.seed_rect = pygame.Rect(305, 204, 160, 30)
        self.random_rect = pygame.Rect(475, 204, 115, 30)

        # Each button returns a mode identifier.
        self.buttons = [
            {
                "label": "Human Player",
                "description": "Play Solitaire manually",
                "mode": "human",
                "rect": pygame.Rect(100, 240, 320, 105)
            },
            {
                "label": "Breadth-First Search",
                "description": "Explore states level by level",
                "mode": "bfs",
                "rect": pygame.Rect(480, 240, 320, 105)
            },
            {
                "label": "Depth-First Search",
                "description": "Explore one path at a time",
                "mode": "dfs",
                "rect": pygame.Rect(100, 385, 320, 105)
            },
            {
                "label": "A* Search",
                "description": "Use a heuristic to guide the search",
                "mode": "astar",
                "rect": pygame.Rect(480, 385, 320, 105)
            },
            {
                "label": "Greedy Best-First",
                "description": "Prioritize promising states",
                "mode": "greedy",
                "rect": pygame.Rect(290, 530, 320, 105)
            }
        ]

    def draw_text(self, text, font, color, center):
        image = font.render(text, True, color)
        rectangle = image.get_rect(center=center)
        self.screen.blit(image, rectangle)

    def draw_button(self, button, mouse_position):
        rectangle = button["rect"]

        hovered = rectangle.collidepoint(mouse_position)

        color = BUTTON_HOVER if hovered else BUTTON

        pygame.draw.rect(
            self.screen,
            color,
            rectangle,
            border_radius=10
        )

        pygame.draw.rect(
            self.screen,
            GOLD if hovered else WHITE,
            rectangle,
            width=2,
            border_radius=10
        )

        self.draw_text(
            button["label"],
            self.button_font,
            WHITE,
            (rectangle.centerx, rectangle.y + 37)
        )

        self.draw_text(
            button["description"],
            self.description_font,
            LIGHT_GREEN,
            (rectangle.centerx, rectangle.y + 72)
        )

    def draw(self):
        self.screen.fill(BACKGROUND)

        # Decorative panel behind the menu.
        pygame.draw.rect(
            self.screen,
            PANEL,
            (65, 55, 770, 610),
            border_radius=18
        )

        self.draw_text(
            "SOLITAIRE",
            self.title_font,
            GOLD,
            (WIDTH // 2, 105)
        )

        self.draw_text(
            "Choose a game mode",
            self.subtitle_font,
            WHITE,
            (WIDTH // 2, 160)
        )

        self.draw_text(
            "Play manually or compare search algorithms",
            self.description_font,
            LIGHT_GREEN,
            (WIDTH // 2, 192)
        )

        self.draw_text("Deal seed:", self.description_font, WHITE, (255, 219))
        pygame.draw.rect(self.screen, BACKGROUND, self.seed_rect, border_radius=4)
        pygame.draw.rect(self.screen, GOLD if self.replace_seed else WHITE, self.seed_rect, 1, border_radius=4)
        self.draw_text(self.seed_text or "Random", self.description_font, WHITE,
                       self.seed_rect.center)
        pygame.draw.rect(self.screen, BUTTON, self.random_rect, border_radius=4)
        self.draw_text("Random seed", self.description_font, WHITE,
                       self.random_rect.center)
        mouse_position = pygame.mouse.get_pos()

        for button in self.buttons:
            self.draw_button(button, mouse_position)

        self.draw_text(
            "Click the seed box to replace it, or choose Random seed; then select a mode.",
            self.description_font,
            WHITE,
            (WIDTH // 2, 690)
        )

        pygame.display.flip()

    def handle_click(self, position):
        if self.seed_rect.collidepoint(position):
            self.replace_seed = True
            return
        if self.random_rect.collidepoint(position):
            self.seed_text = str(secrets.randbelow(2**32))
            self.replace_seed = True
            return
        for button in self.buttons:
            if button["rect"].collidepoint(position):
                self.selected_mode = button["mode"]
                self.running = False
                return

    def run(self):
        while self.running:

            for event in pygame.event.get():

                if event.type == pygame.QUIT:
                    self.running = False
                    self.selected_mode = None

                elif event.type == pygame.MOUSEBUTTONDOWN:
                    if event.button == 1:
                        self.handle_click(event.pos)

                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_BACKSPACE:
                        self.seed_text = "" if self.replace_seed else self.seed_text[:-1]
                        self.replace_seed = False
                    elif event.key == pygame.K_a and event.mod & pygame.KMOD_CTRL:
                        self.replace_seed = True
                    elif event.unicode in "0123456789" and event.unicode and (self.replace_seed or len(self.seed_text) < 12):
                        if self.replace_seed:
                            self.seed_text = ""
                        self.seed_text += event.unicode
                        self.replace_seed = False
                    elif event.key == pygame.K_ESCAPE:
                        self.running = False
                        self.selected_mode = None

            self.draw()
            self.clock.tick(60)

        if self.selected_mode is None:
            return None
        seed = int(self.seed_text) if self.seed_text else secrets.randbelow(2**32)
        return self.selected_mode, seed


def run_menu(seed=42):
    """Display the menu and return (mode, seed), or None."""
    menu = SolitaireMenu(seed=seed)
    return menu.run()
