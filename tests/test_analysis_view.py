"""Inspector scoring, real search observations and GUI handoff regression tests."""
import threading
import time

import pytest

from solitaire.analysis_view import SearchObserver, SearchCancelled, playback_candidates, frontier_label
from solitaire.game import SolitaireGame
from solitaire.solvers import dfs, bfs, astar, greedy
from test_gui_controls import load_gui_module


class RecordingObserver(SearchObserver):
    def __init__(self, algorithm):
        super().__init__(algorithm, enabled=True)
        self.configure(delay=0)
        self.frames = []

    def capture(self, *args, **kwargs):
        super().capture(*args, **kwargs)
        self.frames.append(self.snapshot())


@pytest.mark.parametrize('algorithm,module', [('dfs', dfs), ('bfs', bfs), ('astar', astar), ('greedy', greedy)])
def test_observation_preserves_search(algorithm, module):
    state = SolitaireGame(seed=42).get_state()
    key = state.get_key()
    observer = RecordingObserver(algorithm)
    baseline = module.solve(state, max_states=50)
    result = module.solve(state, max_states=50, observer=observer)
    for field in ('solved', 'solution', 'states_explored', 'reason'):
        assert baseline[field] == result[field]
    assert state.get_key() == key
    first = observer.frames[0]
    assert first.visit == 1 and first.depth == 0
    assert len(first.rows) == 3 and len(first.frontier) == 3
    assert all(r[4] == 'queued' for r in first.rows)
    assert any(r[4] == 'duplicate' for frame in observer.frames for r in frame.rows)
    if algorithm != 'dfs':
        assert any('Branch switch' in frame.branch for frame in observer.frames)
    # First entry actually predicts the next expanded state (no stale root children).
    assert frontier_label(algorithm, first.frontier[0])[0].get_key() == observer.frames[1].state.get_key()
    assert [f.visit for f in observer.frames] == list(range(1, result['states_explored'] + 1))


def test_playback_scores_match_seed42():
    state = SolitaireGame(seed=42).get_state()
    next_move = dfs.solve(state, max_states=1000)['solution'][0]
    rows = playback_candidates('dfs', state, 0, next_move)
    assert [row[2] for row in rows] == ['priority=1', 'priority=3', 'priority=4']
    assert rows[0][4] == 'NEXT IN SOLUTION'
    assert {r[2] for r in playback_candidates('bfs', state, 0)} == {'depth=1'}
    assert {r[2] for r in playback_candidates('astar', state, 0)} == {'f=53'}
    assert {r[2] for r in playback_candidates('greedy', state, 0)} == {'h=578.00', 'h=581.25'}


def wait_for(predicate):
    deadline = time.monotonic() + 2
    while not predicate():
        assert time.monotonic() < deadline
        time.sleep(.005)


def test_pause_step_and_cancel():
    observer = SearchObserver('dfs', enabled=True)
    observer.configure(paused=True)
    cancelled = []
    def worker():
        try:
            dfs.solve(SolitaireGame(seed=42).get_state(), observer=observer)
        except SearchCancelled:
            cancelled.append(True)
    thread = threading.Thread(target=worker, daemon=True)
    thread.start()
    try:
        wait_for(lambda: observer.snapshot() is not None)
        assert observer.snapshot().visit == 1
        observer.configure(step=True)
        wait_for(lambda: observer.snapshot().visit == 2)
        time.sleep(.03)
        assert observer.snapshot().visit == 2
    finally:
        observer.close()
        thread.join(2)
    assert not thread.is_alive() and cancelled


def test_gui_live_inspection_does_not_change_board(monkeypatch):
    gui = load_gui_module(monkeypatch, 'gui')
    app = gui.SolitaireGUI(seed=42)
    key = app.game.get_state().get_key()
    app.handle_click(app.analysis_button.center)
    assert app.analysis_open and not app.is_live_view()
    app.set_analysis_mode('live')
    app.toggle_live_pause()
    app.handle_click(app.solver_buttons['dfs'].center)
    try:
        wait_for(lambda: app.observer.snapshot() is not None)
        app.step_live()
        wait_for(lambda: app.observer.snapshot().visit == 2)
        app.render_frame = app.observer.snapshot()
        assert app.display_state().get_key() != key
        assert app.game.get_state().get_key() == key
        app.handle_click(app.analysis_button.center)
        assert not app.analysis_open
        app.search_thread.join(3)
        app.poll_solver()
        assert not app.searching and app.solver_result['solved']
        assert app.game.get_state().get_key() == key
    finally:
        app.observer.close()
        app.search_thread.join(2)


def test_dfs_branch_switch_and_depth_cutoff():
    observer = RecordingObserver('dfs')
    dfs.solve(SolitaireGame(seed=42).get_state(), max_depth=2, max_states=50, observer=observer)
    assert any('Branch switch' in f.branch for f in observer.frames)
    assert any(f.note == 'Depth cutoff' for f in observer.frames)


@pytest.mark.parametrize('algorithm,module', [('dfs', dfs), ('greedy', greedy)])
def test_successful_observed_solution_matches_normal(algorithm, module):
    state = SolitaireGame(seed=42).get_state()
    observer = SearchObserver(algorithm, enabled=True)
    observer.configure(delay=0)
    baseline = module.solve(state, max_states=1000)
    result = module.solve(state, max_states=1000, observer=observer)
    assert result['solved'] and result['solution'] == baseline['solution']
    assert result['states_explored'] == baseline['states_explored']
    assert observer.snapshot().note == 'Goal reached'


def test_gui_draw_inspector_with_mocked_display(monkeypatch):
    gui = load_gui_module(monkeypatch, 'gui')
    app = gui.SolitaireGUI(seed=42)
    for font in (app.font, app.small_font, app.title_font):
        font.size.side_effect = lambda text: (len(text) * 7, 16)
    app.toggle_analysis()
    app.draw_board()
    app.set_analysis_mode('live')
    app.draw_board()
    observer = RecordingObserver('dfs')
    dfs.solve(app.game.get_state(), max_states=3, observer=observer)
    app.observer = observer
    app.draw_board()
    app.analysis_list = 'frontier'
    app.draw_board()
    app.handle_analysis_click((gui.WIDTH + 30, 300))
    app.draw_board()
    assert app.analysis_preview is not None
    assert app.display_state().get_key() == frontier_label('dfs', observer.snapshot().frontier[0])[0].get_key()
