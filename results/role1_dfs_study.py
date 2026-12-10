"""DFS-only paired experiment. Run: python -m results.role1_dfs_study"""
import argparse
import csv
import json
import platform
from pathlib import Path
from statistics import mean, median
from solitaire.cards import RANKS, SUITS
from solitaire.game import SolitaireGame
from solitaire.rules import apply_move, get_legal_moves
from solitaire.solvers import dfs


def validate(state):
    cards = list(state.stock) + list(state.waste)
    if any(c.face_up for c in state.stock) or any(not c.face_up for c in state.waste):
        raise ValueError('Stock/waste visibility')
    for column in state.tableau:
        cards.extend(column)
        visible = False
        for i, c in enumerate(column):
            if c.face_up:
                if visible and (column[i-1].color == c.color or column[i-1].value != c.value+1):
                    raise ValueError('Tableau order')
                visible = True
            elif visible:
                raise ValueError('Hidden card after visible card')
        if column and not column[-1].face_up:
            raise ValueError('Hidden tableau top')
    for suit, pile in state.foundations.items():
        cards.extend(pile)
        if any(c.suit != suit or c.value != i or not c.face_up for i,c in enumerate(pile,1)):
            raise ValueError('Foundation order')
    if len(cards) != 52 or {(c.suit,c.rank) for c in cards} != {(s,r) for s in SUITS for r in RANKS}:
        raise ValueError('Card conservation')


def replay(initial, result):
    state = initial.copy()
    validate(state)
    if result['solution_length'] != len(result['solution']):
        raise ValueError('Solution length mismatch')
    for move in result['solution']:
        if move not in get_legal_moves(state):
            raise ValueError('Illegal solver move')
        state = apply_move(state, move)
        validate(state)
    if not state.is_won():
        raise ValueError('Solution did not win')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--deals', type=int, default=50)
    p.add_argument('--max-states', type=int, default=1000)
    p.add_argument('--max-depth', type=int, default=300)
    p.add_argument('--output', type=Path, default=Path('results/role1_dfs'))
    a = p.parse_args()
    if min(a.deals,a.max_states)<1 or a.max_depth<0:
        p.error('deals/max-states must be positive; depth nonnegative')
    a.output.mkdir(parents=True,exist_ok=True)
    rows=[]
    for seed in range(a.deals):
        state=SolitaireGame(seed=seed).state
        key=state.get_key()
        for ordered in ([False,True] if seed%2==0 else [True,False]):
            result=dfs.solve(state,max_states=a.max_states,max_depth=a.max_depth,prioritize_moves=ordered)
            if state.get_key()!=key:
                raise ValueError('Initial state mutated')
            if result['solved']:
                replay(state,result)
            row={'seed':seed,'variant':'ordered' if ordered else 'plain','replay_verified':result['solved']}
            row.update({k:v for k,v in result.items() if k not in ('solution','trace','status')})
            rows.append(row)
    with (a.output/'runs.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    summary={'conditions':{'seeds':[0,a.deals-1],'deals':a.deals,'max_states':a.max_states,'max_depth':a.max_depth,'python':platform.python_version(),'platform':platform.platform()},'variants':{}}
    for variant in ('plain','ordered'):
        group=[r for r in rows if r['variant']==variant]
        wins=[r for r in group if r['solved']]
        generated=sum(r['states_generated'] for r in group)
        expanded=sum(r['expanded_nodes'] for r in group)
        duplicates=sum(r['duplicates_skipped'] for r in group)
        summary['variants'][variant]={
            'solved':len(wins),'solve_rate_pct':100*len(wins)/len(group),
            'mean_runtime_ms':1000*mean(r['runtime'] for r in group),
            'median_runtime_ms':1000*median(r['runtime'] for r in group),
            'mean_states_explored':mean(r['states_explored'] for r in group),
            'mean_states_generated':mean(r['states_generated'] for r in group),
            'duplicates_skipped_total':duplicates,'duplicate_rate_pct':100*duplicates/generated if generated else 0,
            'pooled_branching_factor':generated/expanded if expanded else 0,
            'mean_peak_frontier':mean(r['peak_frontier'] for r in group),
            'mean_max_depth':mean(r['max_depth_reached'] for r in group),
            'mean_best_foundation_count':mean(r['best_foundation_count'] for r in group),
            'mean_solution_length_wins_only':mean(r['solution_length'] for r in wins) if wins else None,
            'termination_counts':{reason:sum(r['reason']==reason for r in group) for reason in sorted({r['reason'] for r in group})}}
    (a.output/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    example=dfs.solve(SolitaireGame(seed=42).state,max_states=a.max_states,max_depth=a.max_depth,trace_limit=5)
    (a.output/'seed42_trace.json').write_text(json.dumps(example['trace'],indent=2)+'\n')
    print(json.dumps(summary,indent=2))


if __name__=='__main__':
    main()
