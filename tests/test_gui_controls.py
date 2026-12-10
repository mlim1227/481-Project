"""Headless control tests (no display or Pygame installation required)."""
import importlib.util
import sys
from pathlib import Path
from unittest.mock import MagicMock


class Rect:
    def __init__(self, x, y, w, h):
        self.x, self.y, self.w, self.h = x, y, w, h
        self.center = (x + w // 2, y + h // 2)

    def collidepoint(self, position):
        x, y = position
        return self.x <= x < self.x + self.w and self.y <= y < self.y + self.h


def load_gui_module(monkeypatch, name):
    pygame = MagicMock()
    pygame.Rect = Rect
    pygame.time.get_ticks.return_value = 0
    monkeypatch.setitem(sys.modules, "pygame", pygame)
    path = Path(__file__).resolve().parents[1] / "solitaire" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"test_{name}_isolated", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_seed_and_restart(monkeypatch):
    gui = load_gui_module(monkeypatch, "gui")
    app = gui.SolitaireGUI(seed=42)
    original = app.game.get_state().get_key()
    app.handle_stock_click()
    assert app.game.get_state().get_key() != original
    app.restart()
    assert app.game.get_state().get_key() == original
    assert app.seed == 42


def test_manual_handoff_and_failed_search_preserve_board(monkeypatch):
    gui = load_gui_module(monkeypatch, "gui")
    app = gui.SolitaireGUI(seed=42)
    app.handle_stock_click()
    key = app.game.get_state().get_key()
    calls = []

    def solver(state, **settings):
        calls.append((state.get_key(), settings))
        assert state is not app.game.get_state()
        return dict(algorithm="BFS", solved=False, solution=[], states_explored=1,
                    runtime=0.01, reason="max_states")

    monkeypatch.setitem(gui.SOLVERS, "bfs", solver)
    app.handle_click(app.budget_button.center)
    app.handle_click(app.solver_buttons["bfs"].center)
    app.search_thread.join(timeout=2)
    app.poll_solver()
    assert calls[0][0] == key
    assert calls[0][1] == dict(max_states=100000, max_depth=None, observer=app.observer)
    assert app.solver_result["reason"] == "max_states"
    assert app.game.get_state().get_key() == key
    app.handle_click(app.manual_button.center)
    assert app.mode == "human" and not app.playing
    assert app.game.get_state().get_key() == key


def test_menu_random_seed_and_mode(monkeypatch):
    menu = load_gui_module(monkeypatch, "menu")
    app = menu.SolitaireMenu(seed=42)
    monkeypatch.setattr(menu.secrets, "randbelow", lambda n: 12345)
    app.handle_click(app.random_rect.center)
    assert app.seed_text == "12345"
    app.handle_click(app.buttons[0]["rect"].center)
    assert app.run() == ("human", 12345)
