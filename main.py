"""Main entry point for the Solitaire application."""

import pygame

from solitaire.menu import run_menu
from solitaire.gui import run_game


def main():

    while True:

        mode = run_menu()

        # Exit if the user closes the menu.
        if mode is None:
            break

        # Use the same initial deal for every algorithm comparison.
        seed = 42 if mode != "human" else None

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
