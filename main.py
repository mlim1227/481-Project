"""Main entry point for the Solitaire application."""

import pygame

from solitaire.menu import run_menu
from solitaire.gui import run_game


def main():

    seed = 42
    while True:

        selection = run_menu(seed=seed)

        # Exit if the user closes the menu.
        if selection is None:
            break

        mode, seed = selection

        result = run_game(
            mode=mode,
            seed=seed
        )

        # Exit if the user closes the game window.
        if result is None:
            break

        # If result == "menu", loop back to mode selection.

    pygame.quit()


if __name__ == "__main__":
    main()
