"""Headless Pygame integration tests for solver controls and playback."""
import os
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from time import monotonic, sleep
import pygame
import pytest
from solitaire.cards import Card, RANKS, SUITS
from solitaire.gui import SolitaireGUI
from solitaire.solvers import SOLVERS
from solitaire.solvers.common import SolverResult
from solitaire.state import GameState


@pytest.fixture
def gui():
    application = SolitaireGUI()
    yield application
    if application.worker is not None:
        application.cancel_event.set()
        application.worker.join(timeout=5)
    pygame.quit()


def near_win():
    state = GameState()
    for suit in SUITS:
        state.foundations[suit] = [Card(suit, rank, True) for rank in RANKS]
    state.tableau[0].append(state.foundations["Hearts"].pop())
    return state


def wait_for_worker(gui):
    deadline = monotonic() + 5
    while gui.worker is not None and monotonic() < deadline:
        gui.poll_solver()
        sleep(.01)
    assert gui.worker is None


def test_select_solve_and_play(gui):
    gui.game.state = near_win()
    gui.draw_board()
    gui.handle_click(gui.solver_buttons["A*"].center)
    assert gui.algorithm == "A*"
    gui.handle_click(gui.solver_buttons["Solve"].center)
    wait_for_worker(gui)
    assert gui.measured.result.solved
    assert not gui.game.is_won()
    gui.draw_board()
    gui.handle_click(gui.solver_buttons["Next move"].center)
    assert gui.game.is_won()
    assert gui.solver_status == "Won!"
    assert gui.played == 1
    gui.draw_board()


def test_stop_worker(gui, monkeypatch):
    def wait(state, *, cancelled, **kwargs):
        while not cancelled():
            sleep(.001)
        return SolverResult("cancelled", [], 0, 1, 0.0)
    monkeypatch.setitem(SOLVERS, "BFS", wait)
    gui.start_solver()
    gui.handle_click(gui.solver_buttons["Stop"].center)
    wait_for_worker(gui)
    assert gui.solver_status == "Cancelled"
    assert not gui.solution


def test_manual_click_clears_solution(gui):
    gui.game.state = near_win()
    gui.start_solver()
    wait_for_worker(gui)
    assert gui.solution
    gui.handle_click((75, 75))
    assert not gui.solution
    assert gui.measured is None


def test_restart_clears_metrics(gui):
    gui.game.state = near_win()
    gui.start_solver()
    wait_for_worker(gui)
    gui.handle_click((800, 720))
    assert gui.measured is None and not gui.solution
    assert len(gui.game.state.stock) == 24


def test_waste_requires_matching_foundation(gui):
    state = GameState(waste=[Card("Hearts", "Ace", True)])
    gui.game.state = state
    gui.handle_waste_click()
    gui.handle_foundation_click("Spades")
    assert len(state.waste) == 1
    gui.handle_foundation_click("Hearts")
    assert len(state.foundations["Hearts"]) == 1


def test_autoplay_can_pause(gui):
    gui.game.state = near_win()
    gui.start_solver()
    wait_for_worker(gui)
    button = gui.solver_buttons["Auto play"]
    gui.handle_click(button.center)
    assert gui.auto_play
    gui.handle_click(button.center)
    assert not gui.auto_play and gui.solution
    gui.play_next_move()
    assert gui.game.is_won()
