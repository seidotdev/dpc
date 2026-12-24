"""Bounded exploration. Labels denote attempts, including disabled instructions."""
from collections import Counter
from itertools import product
from pathlib import Path
from random import Random
import csv

# P prepare, C claim, E emit, A accept, S settle, U upgrade, L late return,
# V revoke, X crash, R recover. The provider can complete during an outage.
chains = ('PCEAS', 'UL', 'V', 'XR')


def orders(todo, prefix=''):
    if not any(todo):
        yield prefix
    for i, tasks in enumerate(todo):
        if tasks:
            yield from orders(todo[:i]+(tasks[1:],)+todo[i+1:], prefix+tasks[0])


def samples():
    rng = Random(1729)
    for _ in range(1000):
        todo = list(chains)
        s = ''
        while any(todo):
            i = rng.choice([i for i, tasks in enumerate(todo) if tasks])
            s += todo[i][0]
            todo[i] = todo[i][1:]
        yield s


def run(history, durable, fence, independent, aggregate):
    up = auth = True
    pending = token = spent = changed = settled = False
    claims = emits = accepts = 0
    bad = set()
    for event in history:
        if event == 'A':
            accepts = emits
        elif event == 'X':
            up = token = False
            if not durable and not settled:
                spent = False
        elif event == 'R':
            up = True
            if pending and not spent and auth:
                claims += 1
                spent = True
                # Recovery immediately uses the newly issued token.
                emits += 1
        elif event in 'UV':
            # Control-plane requests during outage are queued before recovery retry.
            if event == 'U':
                changed = True
            else:
                auth = False
        elif up:
            if event == 'P' and auth:
                pending = True
            if event == 'C' and pending and auth and not spent and not changed:
                token = spent = True
                claims += 1
            if event == 'E' and token:
                token = False
                emits += 1
            if event == 'S' and accepts and (independent or auth):
                settled = True
            if event == 'L' and changed and not fence:
                bad.add('stale')
        if claims > 1:
            bad.add('reclaim')
        if emits > 1:
            bad.add('resend')
    # Separate authorized request for a third unit in the presence of this
    # unresolved reservation and one other unresolved unit in a size-2 pool.
    if spent and not settled and not aggregate:
        bad.add('quota')
    if accepts and not settled and (independent or auth):
        settled = True
    if accepts and not settled:
        bad.add('read_block')
    return bad


out = Path(__file__).resolve().parents[1] / 'results'
with (out/'orders.csv').open('w',newline='') as f:
    w = csv.writer(f,lineterminator='\n')
    flags = ('reclaim','resend','stale','quota','read_block')
    w.writerow(['sample','durable','fence','lookup','aggregate','N',*flags,*['first_'+k for k in flags]])
    for name, cases in [('all',list(orders(chains))),('random',list(samples()))]:
        if name == 'all' and len(set(cases)) != 7560:
            raise ValueError('bad interleaving count')
        for variant in product((0,1),repeat=4):
            counts, first = Counter(), {}
            for history in cases:
                errors = run(history,*variant)
                counts.update(errors)
                for key in errors:
                    first.setdefault(key,history)
            w.writerow([name,*variant,len(cases),*[counts[k] for k in flags],
                        *[first.get(k,'') for k in flags]])
