"""Measure peak traced Python allocations during a single solver run."""
from dataclasses import dataclass
import tracemalloc
from solitaire.solvers.common import SolverResult


@dataclass
class MeasuredResult:
    result: SolverResult
    peak_memory_bytes: int


def measure(solver, state, **limits):
    # tracemalloc is process-wide. Call sequentially, never concurrently.
    if tracemalloc.is_tracing():
        raise RuntimeError("Memory tracing is already active.")
    tracemalloc.start()
    try:
        result = solver(state, **limits)
        _, peak = tracemalloc.get_traced_memory()
        return MeasuredResult(result, peak)
    finally:
        tracemalloc.stop()
