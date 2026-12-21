"""Recompute tables 3 and 5-8 of the paper from the published run records (standard library only).

  python revision/paper_tables.py            print the tables
  python revision/paper_tables.py --check    compare with the values printed in the paper
"""
import argparse
import csv
import json
import io
import math
import statistics as st
import sys
from itertools import groupby
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(ROOT/'tools')]
from instance_io import read_opl
from lower_bound import lower_bound

read = lambda p: list(csv.DictReader(p.open(encoding='utf-8-sig', newline='')))
RUNS, REF = read(HERE/'experiments/runs.csv'), {(r['instance'], r['model']): r for r in read(HERE/'experiments/reference_runs_v1.csv')}
BEST = {k: v['makespan'] for k, v in json.loads((HERE/'experiments/best_schedules.json').read_text()).items()}
BASE = [r['instance'] for r in read(ROOT/'instances/manifest.csv')]
EXT = [r['instance'] for r in read(HERE/'instances/manifest.csv')]
CASES = BASE+EXT
DATA = {**{c: read_opl(ROOT/f'instances/opl/{c}.dat') for c in BASE}, **{c: read_opl(HERE/f'instances/opl/{c}.dat') for c in EXT}}
MILP = ('MILP1', 'MILP2', 'MILP3', 'MILP4')
pick = lambda exp, c, m: [r for r in RUNS if r['experiment'] == exp and r['instance'] == c and r['model'] == m]


def bounds(d):
    T, R, P, A = d['processing_time'], d['machine_route'], d['job_to_product'], d['assembly_time']
    chain = [max(sum(t) for t, v in zip(T, P) if v == p) for p in range(1, len(A)+1)]
    mach = max(sum(t for x, r in zip(T, R) for t, k in zip(x, r) if k == m) for m in range(1, d['n_machines']+1))/d['n_factories']
    return dict(LP1=max(a+b for a, b in zip(chain, A)), LB0=lower_bound(d), rho=sum(A)/mach)


B = {c: bounds(DATA[c]) for c in CASES}
gap = lambda c, v: 100*(BEST[c]-v)/BEST[c]
sgm = lambda v: math.exp(st.mean(math.log(x+1) for x in v))-1


def main_run(c, m):
    """(time, proved, feasible) as used in tables 5 and 8: median of five seeds for MILP1 and MILP1-LB on the 26 base instances."""
    if c in BASE:
        if m in ('MILP1', 'MILP1-LB'):
            r = pick('seeds', c, m)
            assert len(r) == 5
            return st.median(float(x['solve_s']) for x in r), sum(x['status'] == 'OPTIMAL' for x in r) >= 3, True
        r = REF[c, m]
        return float(r['solve_s'] or 'nan'), r['status'] == 'OPTIMAL', r['status'] in ('OPTIMAL', 'FEASIBLE')
    (r,) = pick('extended', c, m)
    return float(r['solve_s']), r['status'] == 'OPTIMAL', r['status'] in ('OPTIMAL', 'FEASIBLE')


M = {(c, m): main_run(c, m) for c in CASES for m in MILP+('MILP1-LB', 'CP')}
num = lambda c: int(c[-2:]) if c[-2:].isdigit() else 0
GROUPS = [('DAM01-08', [c for c in BASE if c.startswith('DAM') and num(c) <= 8]), ('DAM09-16', [c for c in BASE if c.startswith('DAM') and num(c) > 8]),
          ('DA01-05', [c for c in BASE if not c.startswith('DAM') and num(c) <= 5]), ('DA06-10', [c for c in BASE if not c.startswith('DAM') and num(c) > 5]),
          ('A2', [c for c in EXT if c.endswith('_A2')])]
for s in ('DAE', 'DAEP'):
    for rho in ((0.5, 0.75, 1.5, 3.0) if s == "DAEP" else (0.5, 1.5, 3.0)):
        GROUPS.append((f'{s} rho={rho}', [c for c in EXT if c.startswith(s) and c[len(s)].isdigit() and abs(B[c]["rho"]-rho) < 0.05]))
assert sorted(c for _, group in GROUPS for c in group) == sorted(CASES)
GROUPS.append(('all', CASES))


def table3():
    out = {}
    for m in ('MILP1', 'MILP2', 'MILP3', 'MILP4', 'MILP1-LB'):
        row = []
        for kind in ('lp', 'root'):
            for big in ('L', 'U'):
                r = {c: pick(f'{kind}_{big}', c, m) for c in BASE}
                row.append('--' if not all(r.values()) else f"{st.mean(gap(c, float(x[0]['best_bound'])) for c, x in r.items()):.2f}")
        out[m] = row
    return out


def table5():
    return {g: [len(x)]+[f"{sum(M[c, m][1] for c in x)}({sum(M[c, m][2] for c in x)})" for m in MILP+('MILP1-LB', 'CP')]
            + [f'{sgm([M[c, m][0] for c in x]):.2f}' for m in ('MILP1', 'MILP1-LB', 'CP')] for g, x in GROUPS}


def table6():
    d = lambda x: [gap(c, B[c]['LB0']) for c in x]
    return {g: [len(x), f"{st.mean(gap(c, B[c]['LP1']) for c in x):.2f}", f'{st.mean(d(x)):.2f}', f'{max(d(x)):.2f}', sum(v == 0 for v in d(x))] for g, x in GROUPS}


def table7():
    return {c: [int(B[c]['LB0']), BEST[c], f"{gap(c, B[c]['LB0']):.2f}"] for c in BASE if BEST[c] > B[c]['LB0']}


def sign_test(a, b):
    n, k = a+b, min(a, b)
    return min(1, 2*sum(math.comb(n, i) for i in range(k+1))/2**n)


def wilcoxon(d):
    """Exact two-sided signed-rank test on integer milliseconds, mean ranks for ties, zero differences removed."""
    d = sorted((x for x in d if x), key=abs)
    ranks, k = [], 0
    for _, g in groupby(d, key=abs):
        g = list(g)
        ranks += [(2*k+len(g)+1, x > 0) for x in g]             # doubled mean ranks are integers
        k += len(g)
    plus, count = sum(r for r, p in ranks if p), {0: 1}
    for r, _ in ranks:
        new = dict(count)
        for s, v in count.items():
            new[s+r] = new.get(s+r, 0)+v
        count = new
    total, low = sum(r for r, _ in ranks), min(plus, sum(r for r, _ in ranks)-plus)
    return min(1, 2*sum(v for s, v in count.items() if s <= low)/2**len(d)) if total else 1


def table8(exclude=()):
    sets = {'DAM': BASE[:0]+[c for c in BASE if c.startswith('DAM')], 'DA': [c for c in BASE if not c.startswith('DAM')], 'A2': dict(GROUPS)['A2'],
            'DAE': [c for c in EXT if c.startswith('DAE') and c[3] != 'P'], 'DAEP': [c for c in EXT if c.startswith('DAEP')], 'all': CASES,
            'LB0=C*': [c for c in CASES if BEST[c] == B[c]['LB0']], 'LB0<C*': [c for c in CASES if BEST[c] > B[c]['LB0']]}
    out = {}
    for k, x in sets.items():
        x = [c for c in x if c not in exclude and M[c, 'MILP1'][1] and M[c, 'MILP1-LB'][1]]
        d = [round(1000*M[c, 'MILP1-LB'][0])-round(1000*M[c, 'MILP1'][0]) for c in x]
        a, b, q = sum(v < 0 for v in d), sum(v > 0 for v in d), st.quantiles(d, n=4, method='inclusive')
        out[k] = [len(x), f'{a}/{b}', f'{st.median(d):.1f}', f'{q[0]:.1f}', f'{q[2]:.1f}', f"{sgm([M[c, 'MILP1'][0] for c in x]):.2f}/{sgm([M[c, 'MILP1-LB'][0] for c in x]):.2f}",
                  f'{sign_test(a, b):.3f}', f'{wilcoxon(d):.3f}']
    return out


def case_csv():
    """One row per distinct input. Keep reference values separate from timed runs."""
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator='\n')
    models = MILP+('MILP1-LB', 'CP')
    w.writerow(['instance', 'group', 'R', 'LP1', 'LB0', 'LP_gap_pct', 'LB0_gap_pct', 'rho', 'table8'] +
               [m+'_'+v for m in models for v in ('s', 'proved', 'feasible')])
    for group, names in GROUPS[:-1]:
        for c in names:
            w.writerow([c, group, BEST[c], B[c]['LP1'], B[c]['LB0'],
                        round(gap(c, B[c]['LP1']), 6), round(gap(c, B[c]['LB0']), 6), round(B[c]['rho'], 6),
                        int(M[c, 'MILP1'][1] and M[c, 'MILP1-LB'][1])] +
                       [v for m in models for t, p, f in [M[c, m]] for v in (t if math.isfinite(t) else '', int(p), int(f))])
    return buf.getvalue()


TABLES = {'Table 3: average gap (%) of LP (M=L, M=U) and root bound (M=L, M=U)': table3, 'Table 5: instances, proved optimal (feasible) per model, shifted geometric mean time of MILP1, MILP1-LB, CP': table5,
          'Table 6: instances, average LP1 gap, average, maximum gap of LB0 (%), number with LB0 = C*': table6, 'Table 7: LB0, C*, gap (%)': table7,
          'Table 8: instances, faster/slower, median and quartiles of the difference (ms), shifted geometric means, sign test, Wilcoxon test': table8}

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--check', action='store_true')
    p.add_argument('--csv', type=Path, help='export the 60 analysis rows')
    a = p.parse_args()
    if a.csv:
        a.csv.write_bytes(case_csv().encode('utf-8'))
    result = {}
    for title, f in TABLES.items():
        result[title[:7]] = {k: [str(v) for v in r] for k, r in f().items()}
        if not a.check:
            print(title)
            for k, r in result[title[:7]].items():
                print('  ', k.ljust(14), '  '.join(v.rjust(8) for v in r))
            print()
    sensitivity = table8(exclude={'DA10'})['all']
    print('Table 8 without DA10 (n, faster/slower, sign p, Wilcoxon p):', *sensitivity[:2], *sensitivity[-2:])
    if a.check:
        if sensitivity[:2]+sensitivity[-2:] != [49, '28/21', '0.392', '0.815']:
            sys.exit('Table 8 sensitivity mismatch')
        if (HERE/'experiments/paper_cases.csv').read_text(encoding='utf-8') != case_csv():
            sys.exit('Analysis CSV mismatch')
        paper = json.loads((HERE/'experiments/paper_values.json').read_text(encoding='utf-8'))
        if paper.keys() != result.keys():
            sys.exit("Table list mismatch")
        for t, rows in paper.items():
            if rows != result[t]:
                sys.exit(f'{t}: {[(k, rows[k], result[t].get(k)) for k in rows if rows[k] != result[t].get(k)]}')
        print(f'Passed: {sum(len(r) for t in paper.values() for r in t.values())} values of tables 3 and 5-8 agree with the paper.')
