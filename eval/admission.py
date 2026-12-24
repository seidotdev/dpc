"""Run the frozen finite quota workload. No access to provider outcomes."""
import csv
import itertools as it
from collections import Counter
from pathlib import Path

import z3

out = Path(__file__).resolve().parents[1] / 'results'


def worlds(k, n, evidence):
    for bits in it.product((0, 1), repeat=n):
        if sum(bits) > k:
            continue
        if evidence == 'pairs' and any(a and b for a, b in zip(bits[::2], bits[1::2])):
            continue
        if evidence == 'global' and sum(bits) > 1:
            continue
        yield sum(bits)


def smt(k, n, d, evidence, shared):
    x = [z3.Int(f'x{i}') for i in range(n)]
    solver = z3.Solver()
    for v in x:
        solver.add(v >= 0, v <= 1)
    solver.add(sum(x) <= k)
    if evidence == 'pairs':
        for i in range(1, n, 2):
            solver.add(x[i-1] + x[i] <= 1)
    if evidence == 'global':
        solver.add(sum(x) <= 1)
    solver.add((sum(x) if shared else 0) + d > k)
    outcome = solver.check()
    if outcome == z3.unknown:
        return None
    return outcome == z3.unsat


def policies(k, n, d, evidence, shared, same):
    bound = (n + 1) // 2 if evidence == 'pairs' else n
    return (not n, not n or not same, not (shared and n) or d + 1 <= k,
            not shared or not n, not shared or d + bound <= k)


totals = [Counter() for _ in range(6)]
with (out / 'admission.csv').open('w', newline='') as f:
    w = csv.writer(f, lineterminator='\n')
    w.writerow(['capacity', 'pending', 'demand', 'evidence', 'shared', 'same_channel',
                'smt_safe', *[f'B{i}' for i in range(6)]])
    for k, n, d, e, s, c in it.product(range(1,7), range(7), range(1,4),
                                        ('free','pairs','global'), range(2), range(2)):
        safe = all((u if s else 0) + d <= k for u in worlds(k, n, e))
        check = smt(k, n, d, e, s)
        if check is not None and check != safe:
            raise ValueError((k,n,d,e,s,c,check,safe))
        offer = [d <= k and p for p in policies(k,n,d,e,s,c)] + [safe]
        w.writerow([k,n,d,e,s,c,check,*map(int,offer)])
        for t, allow in zip(totals,offer):
            t['TP' if safe and allow else 'FN' if safe else 'FP' if allow else 'TN'] += 1
for i,t in enumerate(totals):
    print('B'+str(i), *(t[key] for key in ('TP','FP','FN','TN')))
