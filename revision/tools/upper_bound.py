"""Feasible upper bound of a DAJSP instance: factory assignment with local search, Giffler-Thompson active schedules, assembly by earliest release.

  python revision/tools/upper_bound.py instances/opl/DA01.dat --seconds 25
The result depends on the time budget; the schedules used in the paper are stored in revision/experiments/upper_bounds.json.
"""
import argparse
import itertools
import random
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1]/'tools')]
from instance_io import read_opl, validate
from schedule_check import check

RULES = ('product_mwkr', 'product_est', 'product_spt', 'mwkr')


def factory_schedule(d, jobs, rank, rule):
    """Active schedule of one factory; ties in the conflict set are broken by the rank of the product and a dispatching rule."""
    T, R = d['processing_time'], d['machine_route']
    nxt, ready, free, left, start = {i: 0 for i in jobs}, {i: 0 for i in jobs}, {}, {i: sum(T[i]) for i in jobs}, {}
    for _ in range(sum(len(T[i]) for i in jobs)):
        cand = [i for i in jobs if nxt[i] < len(T[i])]
        begin = {i: max(ready[i], free.get(R[i][nxt[i]], 0)) for i in cand}
        first = min(cand, key=lambda i: begin[i]+T[i][nxt[i]])
        end, machine = begin[first]+T[first][nxt[first]], R[first][nxt[first]]
        conflict = [i for i in cand if R[i][nxt[i]] == machine and begin[i] < end]
        key = {'product_mwkr': lambda i: (rank[i], -left[i]), 'mwkr': lambda i: (-left[i], rank[i]),
               'product_spt': lambda i: (rank[i], T[i][nxt[i]]), 'product_est': lambda i: (rank[i], begin[i])}[rule]
        i = min(conflict, key=key)
        j = nxt[i]
        start[i, j] = begin[i]
        ready[i] = free[machine] = begin[i]+T[i][j]
        left[i] -= T[i][j]
        nxt[i] += 1
    return start


def evaluate(d, assign, order, rule):
    T, A = d['processing_time'], d['assembly_time']
    rank = [order.index(p) for p in d['job_to_product']]
    start = {}
    for f in range(d['n_factories']):
        start.update(factory_schedule(d, [i for i, g in enumerate(assign) if g == f], rank, rule))
    release = [max(start[i, len(T[i])-1]+T[i][-1] for i, v in enumerate(d['job_to_product']) if v == p) for p in range(1, len(A)+1)]
    now, assembly = 0, []
    for p in sorted(range(len(A)), key=lambda p: (release[p], -A[p])):
        begin = max(now, release[p])
        now = begin+A[p]
        assembly.append([p+1, begin, now])
    return now, start, assembly


def solve(d, seconds, seed=1):
    rng, n, F, P = random.Random(seed), d['n_jobs'], d['n_factories'], d['n_products']
    if P > 5:
        raise ValueError('All product orders are enumerated; at most five products are supported')
    orders, work, stop = list(itertools.permutations(range(1, P+1))), [sum(t) for t in d['processing_time']], time.monotonic()+seconds

    def every(assign):
        return min(((evaluate(d, assign, o, r), o, r) for o in orders for r in RULES), key=lambda x: x[0][0])

    def starts():
        a = [0]*n
        for p in range(1, P+1):
            for r, i in enumerate(sorted((i for i in range(n) if d['job_to_product'][i] == p), key=lambda i: -work[i])):
                a[i] = (r+p) % F
        yield a
        a, load = [0]*n, [0]*F
        for i in sorted(range(n), key=lambda i: -work[i]):
            a[i] = load.index(min(load))
            load[a[i]] += work[i]
        yield a
        while True:
            yield [rng.randrange(F) for _ in range(n)]
    best = None
    for a in starts():
        sol, order, rule = every(a)
        improved = True
        while improved and time.monotonic() < stop:
            improved = False
            moves = [(i, f, None) for i in range(n) for f in range(F) if f != a[i]]+[(i, None, j) for i in range(n) for j in range(i+1, n) if a[i] != a[j]]
            rng.shuffle(moves)
            for i, f, j in moves:
                b = a[:]
                if j is None:
                    b[i] = f
                else:
                    b[i], b[j] = b[j], b[i]
                new = evaluate(d, b, order, rule)
                if new[0] < sol[0]:
                    a, improved = b, True
                    sol, order, rule = min((new, order, rule), every(a), key=lambda x: x[0][0])
                    break
        if best is None or sol[0] < best[0][0]:
            best = sol, a
        if time.monotonic() >= stop:
            break
    (u, start, assembly), a = best
    operations = [[i+1, j+1, d['machine_route'][i][j], a[i]+1, s, s+d['processing_time'][i][j]] for (i, j), s in sorted(start.items())]
    check(d, u, operations, assembly)
    return dict(U=u, operations=operations, assembly=assembly)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('input', type=Path)
    p.add_argument('--seconds', type=float, default=25)
    p.add_argument('--seed', type=int, default=1)
    a = p.parse_args()
    print('U =', solve(validate(read_opl(a.input), require_nonempty=True), a.seconds, a.seed)['U'])
