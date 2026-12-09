"""State features and configurable scoring for informed search."""
from dataclasses import dataclass
from math import isfinite

from solitaire.state import GameState


@dataclass(frozen=True)
class Features:
    remaining: int
    hidden: int
    stock: int

    @property
    def foundations(self):
        return 52 - self.remaining


def features(state: GameState) -> Features:
    return Features(52 - sum(map(len, state.foundations.values())),
                    sum(not card.face_up for col in state.tableau for card in col),
                    len(state.stock))


@dataclass(frozen=True)
class Weights:
    remaining: float = 4
    hidden: float = 3
    stock: float = 1

    def __post_init__(self):
        values = (self.remaining, self.hidden, self.stock)
        if not all(isfinite(v) and v >= 0 for v in values) or not any(values):
            raise ValueError("Weights must be finite, nonnegative and not all zero.")

    def score(self, f: Features):
        return self.remaining * f.remaining + self.hidden * f.hidden + self.stock * f.stock

    @property
    def admissible(self):
        # Each foundation move and necessary stock draw is a separate action.
        # Hidden-card exposure can overlap with a foundation move.
        return self.remaining <= 1 and self.hidden == 0 and self.stock <= 1


GREEDY_PROFILES = {
    "balanced": Weights(4, 3, 1),
    "foundation": Weights(8, 3, 1),
    "hidden": Weights(4, 8, 1),
    "stock": Weights(4, 3, 5),
    "equal": Weights(1, 1, 1),
}
ASTAR_PROFILES = {
    "remaining+stock": Weights(1, 0, 1),
    "remaining-only": Weights(1, 0, 0),
}
DEFAULT_ASTAR = ASTAR_PROFILES["remaining+stock"]
DEFAULT_GREEDY = GREEDY_PROFILES["balanced"]


def remaining(state):
    return 52 - sum(map(len, state.foundations.values()))


def heuristic(state):
    return DEFAULT_ASTAR.score(features(state))


def greedy_heuristic(state):
    return DEFAULT_GREEDY.score(features(state))
