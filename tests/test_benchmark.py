"""Benchmark contract, aggregation and output tests."""
import csv
import tracemalloc
import pytest
from results.benchmark import FIELDS, run_experiments, summarize, verify_solution, write_csv
from results.plot_results import plot_results
from solitaire.game import SolitaireGame
from solitaire.solvers import SOLVERS
from solitaire.solvers.common import SolverResult
from solitaire.solvers.measurement import measure


def test_measure_reports_memory_and_cleans_up():
    state = SolitaireGame(seed=0).get_state()
    run = measure(SOLVERS["BFS"], state, max_states=1)
    assert run.peak_memory_bytes > 0
    assert not tracemalloc.is_tracing()
    assert run.result.status == "state_limit"


def test_measure_cleans_up_after_error():
    def fail(state):
        raise RuntimeError("test")
    with pytest.raises(RuntimeError):
        measure(fail, None)
    assert not tracemalloc.is_tracing()


def test_experiments_identical_seeds(monkeypatch):
    seen = []
    def solver(state, **limits):
        seen.append(state.get_key())
        return SolverResult("state_limit", [], 1, 2, 0.01)
    monkeypatch.setitem(SOLVERS, "BFS", solver)
    monkeypatch.setitem(SOLVERS, "DFS", solver)
    rows = run_experiments([3, 5], ["BFS", "DFS"], 1, 2)
    assert seen[0] == seen[1]
    assert seen[2] == seen[3]
    assert seen[0] != seen[2]
    assert len(rows) == 4
    assert all(row["max_states"] == 1 and row["time_limit_seconds"] == 2 for row in rows)


def test_summary_and_graphs(tmp_path):
    rows = [
        dict(algorithm="BFS", seed=i, status="solved" if i == 1 else "state_limit",
             solved=i, runtime_seconds=2+i, peak_memory_bytes=2**20,
             states_explored=10+10*i, states_generated=30,
             solution_moves=5 if i else "", max_states=100, time_limit_seconds=5)
        for i in range(2)
    ]
    summary = summarize(rows)[0]
    assert summary["win_rate_percent"] == 50
    assert summary["mean_runtime_seconds"] == 2.5
    assert summary["mean_peak_memory_mib"] == 1
    assert summary["mean_states_explored"] == 15
    assert summary["mean_solution_moves"] == 5
    data = tmp_path / "runs.csv"
    write_csv(data, rows, FIELDS)
    with data.open() as f:
        assert len(list(csv.DictReader(f))) == 2
    plot_results(data, tmp_path / "graphs")
    assert {p.name for p in (tmp_path / "graphs").glob("*.png")} == {
        "runtime.png", "memory.png", "states_explored.png", "win_rate.png"
    }


def test_reject_fake_win():
    state = SolitaireGame(seed=0).get_state()
    with pytest.raises(ValueError):
        verify_solution(state, SolverResult("solved", [], 1, 1, .01))
