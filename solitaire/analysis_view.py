"""Optional, read-only search inspection shared by the GUI and solvers."""
from dataclasses import dataclass
from threading import Condition
from time import monotonic

from solitaire.rules import get_legal_moves, apply_move


class SearchCancelled(Exception):
    pass


def card_label(card):
    rank = {'Ace': 'A', 'Jack': 'J', 'Queen': 'Q', 'King': 'K'}.get(card.rank, card.rank)
    return rank + {'Hearts': 'H', 'Diamonds': 'D', 'Clubs': 'C', 'Spades': 'S'}[card.suit]


def move_label(state, move):
    kind = move['type']
    if kind == 'draw_stock':
        return 'Draw stock'
    if kind == 'recycle_stock':
        return 'Recycle waste'
    if kind.startswith('waste'):
        card = state.waste[-1]
        source = 'Waste'
    elif kind.startswith('foundation'):
        card = state.foundations[move['suit']][-1]
        source = 'Foundation'
    else:
        col = state.tableau[move['source']]
        card = col[move.get('start_index', len(col) - 1)]
        source = f"C{move['source'] + 1}"
        if kind == 'tableau_to_tableau' and len(col) - move['start_index'] > 1:
            source += f" ({len(col) - move['start_index']} cards)"
    target = ('Foundation' if kind.endswith('foundation') else f"C{move['destination'] + 1}")
    return f'{card_label(card)}: {source} -> {target}'


def candidate(algorithm, state, move, depth, outcome='legal', child=None):
    """Use the solver's real scoring function, not a second heuristic."""
    from solitaire.solvers import dfs, astar, greedy
    g = depth + 1
    if algorithm == 'dfs':
        score = dfs._move_priority(state, move)
        detail = ('Foundation advance', 'Reveal hidden card', 'Waste to tableau',
                  'Draw / recycle', 'Other tableau move', 'Foundation retreat')[score]
        value = f'priority={score}'
    elif algorithm == 'bfs':
        value, detail = f'depth={g}', 'FIFO; ties follow generation order'
    elif algorithm == 'astar':
        h = astar._heuristic(child if child is not None else apply_move(state, move))
        value, detail = f'f={g+h}', f'g={g} + h={h}'
    elif algorithm == 'greedy':
        child = child if child is not None else apply_move(state, move)
        h = greedy._heuristic(child)
        remaining = 52 - sum(map(len, child.foundations.values()))
        hidden = sum(not c.face_up for col in child.tableau for c in col)
        visible = sum(c.face_up for col in child.tableau for c in col)
        value, detail = f'h={h:.2f}', f'10*{remaining} + 3*{hidden} - .25*{visible}'
    else:
        value, detail = 'legal', 'Manual play'
    return (dict(move), move_label(state, move), value, detail, outcome)


def playback_candidates(algorithm, state, depth, next_move=None):
    from solitaire.solvers.dfs import _move_priority
    moves = get_legal_moves(state)
    if algorithm == 'dfs':
        moves.sort(key=lambda m: _move_priority(state, m))
    return [candidate(algorithm, state, m, depth,
                      'NEXT IN SOLUTION' if m == next_move else 'legal') for m in moves]


@dataclass(frozen=True)
class SearchFrame:
    state: object
    visit: int
    depth: int
    rows: tuple
    frontier: tuple
    note: str
    skipped: int
    branch: str
    algorithm: str


def frontier_entries(algorithm, frontier):
    """All pending entries, in actual pop order (heap ties preserved)."""
    if algorithm == 'dfs':
        return tuple(reversed(frontier))
    if algorithm == 'bfs':
        return tuple(frontier)
    return tuple(sorted(frontier, key=lambda e: e[:3] if algorithm == 'astar' else e[:2]))


def frontier_label(algorithm, entry):
    if algorithm in ('dfs', 'bfs'):
        state, _, depth = entry
        score = f'depth={depth}'
    elif algorithm == 'astar':
        f, depth, _, state, _ = entry
        score = f'f={f}  g={depth}'
    else:
        h, _, state, _, depth = entry
        score = f'h={h:.2f}  depth={depth}'
    return state, score + f'  foundations={sum(map(len, state.foundations.values()))}/52'


class SearchObserver:
    """Worker publishes immutable frames; GUI controls pacing with a condition.

    Normal mode does not build frames. Search state objects are never mutated by
    the solvers after construction. No Pygame calls are made from the worker.
    """
    def __init__(self, algorithm, enabled=False):
        self.algorithm = algorithm
        self.condition = Condition()
        self.enabled = enabled
        self.paused = False
        self.permits = 0
        self.closed = False
        self.frame = None
        self.delay = 0.35
        self.previous_children = set()
        self.last_visit = 0
        self.skipped = 0

    def configure(self, *, enabled=None, paused=None, step=False, delay=None):
        with self.condition:
            if enabled is not None:
                self.enabled = enabled
            if paused is not None:
                self.paused = paused
                self.permits = 0
            if step:
                self.paused = True
                self.permits = 1
            if delay is not None:
                self.delay = delay
            self.condition.notify_all()

    def close(self):
        with self.condition:
            self.closed = True
            self.condition.notify_all()

    def wants_frame(self):
        with self.condition:
            if self.closed:
                raise SearchCancelled()
            return self.enabled

    def capture(self, state, visit, depth, rows, frontier, note, accepted=()):
        with self.condition:
            if self.closed:
                raise SearchCancelled()
            if not self.enabled:
                return
            key = state.get_key()
            if self.last_visit + 1 != visit or not self.last_visit:
                branch = 'First observed expansion'
            elif key in self.previous_children:
                branch = 'Continues from previous expansion'
            else:
                branch = ('Branch switch / backtrack to pending state' if self.algorithm == 'dfs'
                          else 'Branch switch to another pending state')
            self.previous_children = set(accepted)
            self.last_visit = visit
            rows = tuple(rows)
            self.skipped += sum(row[4] == 'duplicate' for row in rows)
            self.frame = SearchFrame(state, visit, depth, tuple(rows),
                                     frontier_entries(self.algorithm, frontier),
                                     note, self.skipped, branch, self.algorithm)
            deadline = monotonic() + self.delay
            while self.enabled and not self.closed:
                if self.paused:
                    if self.permits:
                        self.permits -= 1
                        break
                    self.condition.wait()
                else:
                    remaining = deadline - monotonic()
                    if remaining <= 0:
                        break
                    self.condition.wait(remaining)
            if self.closed:
                raise SearchCancelled()

    def snapshot(self):
        with self.condition:
            return self.frame
