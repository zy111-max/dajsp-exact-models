"""Regenerate the 34 extended instances: A2 (assembly times of DA01-DA10 doubled), DAE01-DAE12 and DAEP01-DAEP12.

  python revision/tools/generate_instances.py --check          compare with the published files
  python revision/tools/generate_instances.py --out NEW_FOLDER write OPL files
Processing data of DAE and DAEP: generator of Taillard (1993). rho = total assembly time / LBmach.
"""
import argparse
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT/'tools')]
from instance_io import read_opl


def draw(seed, low, high):
    k = seed//127773
    seed = 16807*(seed % 127773)-k*2836
    seed += 2147483647 if seed < 0 else 0
    return seed, low+int(seed/2147483647*(high-low+1))


def taillard(n, m, time_seed, machine_seed):
    T, R, s = [[0]*m for _ in range(n)], [list(range(1, m+1)) for _ in range(n)], time_seed
    for i in range(n):
        for j in range(m):
            s, T[i][j] = draw(s, 1, 99)
    s = machine_seed
    for i in range(n):
        for j in range(m):
            s, r = draw(s, j, m-1)
            R[i][j], R[i][r] = R[i][r], R[i][j]
    return T, R


def extended(index, n, F, rho, at_least):
    m, P = 15, 5
    T, R = taillard(n, m, 20261216+7919*index, 19840612+104729*index)
    rng = random.Random(1000+index)
    while True:
        product = [rng.randint(1, P) for _ in range(n)]
        if min(product.count(p) for p in range(1, P+1)) >= at_least:
            break
    lbmach = max(sum(t for times, route in zip(T, R) for t, k in zip(times, route) if k == machine) for machine in range(1, m+1))/F
    s, raw = 123456789+7777*index, []
    for _ in range(P):
        s, v = draw(s, 1, 99)
        raw.append(v)
    return dict(n_jobs=n, n_machines=m, n_factories=F, n_products=P, processing_time=T, machine_route=R, job_to_product=product,
                assembly_time=[max(1, round(v/sum(raw)*rho*lbmach)) for v in raw])


def text(d):
    matrix = lambda rows: '[\n'+',\n'.join('  ['+', '.join(f'{x:3d}' for x in r)+']' for r in rows)+'\n]'
    return (f"n_jobs = {d['n_jobs']};\nn_machines = {d['n_machines']};\nn_ops_per_job = {d['n_machines']};\n"
            f"n_factories = {d['n_factories']};\nn_products = {d['n_products']};\n\nprocessing_time = {matrix(d['processing_time'])};\n\n"
            f"machine_route = {matrix(d['machine_route'])};\n\njob_to_product = [{', '.join(map(str, d['job_to_product']))}];\n\n"
            f"assembly_time = [{', '.join(map(str, d['assembly_time']))}];\n")


def build():
    out = {}
    for k in range(1, 11):
        d = read_opl(ROOT/f'instances/opl/DA{k:02d}.dat')
        out[f'DA{k:02d}_A2'] = dict(d, assembly_time=[2*t for t in d['assembly_time']])
    sizes = [(20, 2), (20, 3), (30, 2), (30, 3)]
    for g, (n, F) in enumerate(sizes):
        for q, rho in enumerate((0.5, 1.5, 3.0)):
            out[f'DAE{3*g+q+1:02d}'] = extended(3*g+q+1, n, F, rho, 1)
    for g, (n, F) in enumerate(sizes):
        d = extended(3*g+1, n, F, 0.5, 2)
        # In the 30-job groups only, replace the duplicate low-load input.
        for q, factor in enumerate((1.5 if n == 30 else 1, 3, 6)):
            out[f'DAEP{3*g+q+1:02d}'] = dict(d, assembly_time=[round(factor*t) for t in d['assembly_time']])
    return out


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--check', action='store_true')
    p.add_argument('--out', type=Path)
    a = p.parse_args()
    cases = build()
    if a.check:
        for name, d in cases.items():
            if (HERE.parent/f'instances/opl/{name}.dat').read_bytes() != text(d).encode():
                sys.exit(f'Different file: {name}')
        print(f'Passed: {len(cases)} regenerated files are identical to the published ones.')
    if a.out:
        a.out.mkdir(parents=True, exist_ok=False)
        for name, d in cases.items():
            (a.out/f'{name}.dat').write_bytes(text(d).encode())
