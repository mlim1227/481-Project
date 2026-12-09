import json
from results.heuristic_experiment import experiment, BASELINES
from results.failure_analysis import analyze, load_csv, compare_decisions, verify_best_paths
from results.plot_analysis import plot_analysis


def test_full_experiment_outputs_and_replay(tmp_path):
    profiles = {k: BASELINES[k] for k in ("BFS", "Greedy")}
    rows = experiment([0, 1], profiles, 3, 2, 2, tmp_path)
    assert len(rows) == 4
    assert all(r["trace_rows"] == 2 for r in rows)
    assert len(load_csv(tmp_path / "search_traces.csv")) == 8
    assert len((tmp_path / "best_paths.jsonl").read_text().splitlines()) == 4
    summary = analyze(tmp_path)
    assert sum(r["attempts"] for r in summary) == 4
    assert sum(r["state_limit"] for r in summary) == 4
    failures = load_csv(tmp_path / "failures.csv")
    assert len(failures) == 4
    assert all("solvability unknown" in r["termination_explanation"] for r in failures)
    comparisons = load_csv(tmp_path / "decision_comparison.csv")
    assert len(comparisons) == 4
    assert all(sum(json.loads(r["incoming_move_counts"]).values()) == 1 for r in comparisons)
    plot_analysis(tmp_path)
    assert len(list((tmp_path / "graphs").glob("*.png"))) == 7
    experiment([0, 1], profiles, 3, 2, 2, tmp_path)
    verify_best_paths(tmp_path, load_csv(tmp_path / "runs.csv"))
    assert len((tmp_path / "best_paths.jsonl").read_text().splitlines()) == 4


def test_zero_trace_is_supported(tmp_path):
    experiment([0], {"BFS": BASELINES["BFS"]}, 1, 2, 0, tmp_path)
    assert compare_decisions(load_csv(tmp_path / "search_traces.csv")) == []
    analyze(tmp_path)
