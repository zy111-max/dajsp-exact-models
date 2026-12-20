"""Runner of the revision experiments. Without --run or --prepare it only prints the plan.

Examples (run from the repository root):
  python revision/run_revision.py --smoke --run
  python revision/run_revision.py --instances extended --models MILP1 MILP1-LB CP --threads 2 --run
  python revision/run_revision.py --instances base --models MILP1 MILP2 MILP4 --lp --big-m U --run
  python revision/run_revision.py --instances base --models MILP3 --big-m U --tight-h --window --run
"""
import argparse
import csv
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(ROOT), str(ROOT/'tools'), str(HERE/'tools')]
import run_experiments as v1                                   # wrapper and memory sampling of release v1.0.0
from instance_io import read_opl, validate
from lower_bound import lower_bound
from schedule_check import check

MODELS = {'MILP1': 'MILP1', 'MILP1-LB': 'MILP1', 'MILP2': 'MILP2', 'MILP3': 'MILP3', 'MILP4': 'MILP4', 'CP': 'CP'}
EXPORT = {'MILP1': ('X[i][f]', 'B[i][j]', 'A[p]'), 'MILP2': ('Z_if[i][f]', 'B_ij[i][j]', 'A_p[p]'), 'MILP3': ('X[i][f]', 'B[i][j]', 'A[p]'),
          'MILP4': ('X[i][f]', 'S[i][j]', 'A[p]'), 'CP': ('alt_ops[i][j][f].present', 'ops[i][j].start', 'assembly[p].start')}


def manifests():
    out = {}
    for path, base in ((ROOT/'instances/manifest.csv', ROOT), (HERE/'instances/manifest.csv', HERE)):
        with path.open(encoding='utf-8-sig', newline='') as fp:
            for r in csv.DictReader(fp):
                out[r['instance']] = dict(path=base/r['data_file'], limit=int(float(r['time_limit_s'])), base=base is ROOT)
    return out


CASES = manifests()
UPPER = json.loads((HERE/'experiments/upper_bounds.json').read_text(encoding='utf-8'))
SMOKE = {'TINY': (ROOT/'validation/TINY.dat', 7), 'TABLE1': (HERE/'validation/TABLE1.dat', 17)}


def load(name):
    d = validate(read_opl(SMOKE[name][0] if name in SMOKE else CASES[name]['path']), require_nonempty=True)
    if any(len(row) != d['n_machines'] for row in d['processing_time']):
        raise ValueError('The OPL models use complete routes only')
    return d


def settings(name, d):
    """L: sum of all processing and assembly times; U: makespan of a verified schedule; H: time range of MILP3."""
    H = sum(map(sum, d['processing_time']))
    u = UPPER[name]
    check(d, u['U'], u['operations'], u['assembly'])
    return dict(L=H+sum(d['assembly_time']), U=u['U'], H=H, Htight=min(H, u['U']-min(d['assembly_time'])), LB0=lower_bound(d))


def export_code(stem):
    x, b, a = EXPORT[stem]
    return '''
    if(ok) {
        var plan=new IloOplOutputFile("schedule.csv");
        for(var i=1;i<=opl.n_jobs;i++)
          for(var j=1;j<=opl.n_ops_per_job;j++)
            for(var f=1;f<=opl.n_factories;f++)
              if(opl.@X@>0.5) plan.writeln("J,",i,",",j,",",f,",",Math.round(opl.@B@));
        for(var p=1;p<=opl.n_products;p++)
          plan.writeln("P,",p,",",Math.round(opl.@A@));
        plan.close();
    }
    '''.replace('@X@', x).replace('@B@', b).replace('@A@', a)


def prepare(folder, model, d, s, a, seed, limit):
    """Write model.mod, input.dat and main.mod of one run."""
    folder.mkdir(parents=True, exist_ok=False)
    stem = MODELS[model]
    code = (HERE/'models'/(stem+'.mod')).read_text(encoding='utf-8')
    if a.lp:
        code, n = re.subn(r'(?m)^dvar boolean (\w+\[.*?\]);', r'dvar float \1 in 0..1;', code)
        if not n or re.search(r'(?m)^dvar (boolean|int)', code):
            raise ValueError('Incomplete LP conversion')
    M = s[a.big_m]
    params = dict(n_ops_per_job=d['n_machines'], **d)
    if stem != 'CP':
        params['BigM' if stem == 'MILP4' else 'M'] = M
    if stem == 'MILP3':
        params.update(H=s['Htight'] if a.tight_h else s['H'], U=s['U'], useWin=int(a.window))
    if stem == 'MILP1':
        params['target'] = s['LB0'] if model == 'MILP1-LB' else 0
    (folder/'model.mod').write_text(code, encoding='utf-8')
    (folder/'input.dat').write_text(''.join(f'{k}={json.dumps(v)};\n' for k, v in params.items()))
    text = v1.wrapper(stem, '', 'input.dat', None, 'raw.csv', limit, dict(milp_threads=a.threads, cp_workers=a.threads), 'size.csv')
    text = re.sub(r'new IloOplModelSource\("[^"]*"\)', 'new IloOplModelSource("model.mod")', text)
    if stem != 'CP':
        setup = f'solver.randomseed={seed}; solver.mipdisplay=4; solver.epgap=0; solver.epagap=0;'
        if a.root:
            setup += ' solver.nodelim=0;'
        if a.node_file:
            setup += ' solver.nodefileind=3; solver.workmem=256;'
        text = text.replace('var opl=new', setup+'\n  var opl=new')
        if a.lp:
            text = text.replace('solver.getBestObjValue()', '(raw==1?solver.getObjValue():"")').replace('ok?solver.getMIPRelativeGap():""', '""')
        else:
            text = text.replace('var out=new', 'writeln("@@NODES=",solver.getNnodes());var out=new')
    else:
        text = text.replace('var opl=new', f'solver.param.RandomSeed={seed}; var opl=new')
    if not a.lp:
        text = text.replace('out.close();', 'out.close();'+export_code(stem))
    (folder/'main.mod').write_text(text, encoding='utf-8')
    return dict(M=M if stem != 'CP' else '', H=params.get('H', ''), U=s['U'], lower_bound=params.get('target', '') or '')


def verify(folder, d, result):
    ops, assembly = [], []
    with (folder/'schedule.csv').open() as fp:
        for kind, *values in csv.reader(fp):
            *idx, v = map(float, values)
            t = int(v)
            if kind == 'J':
                i, j, f = map(int, idx)
                ops.append([i, j, d['machine_route'][i-1][j-1], f, t, t+d['processing_time'][i-1][j-1]])
            else:
                p = int(idx[0])
                assembly.append([p, t, t+d['assembly_time'][p-1]])
    c = max(e for _, _, e in assembly)
    check(d, c, ops, assembly)
    if c > float(result['Objective'])+1e-3 or (result['Status'] == 'OPTIMAL' and abs(c-float(result['Objective'])) > 1e-3):
        raise ValueError('Reconstructed objective disagrees')
    return c


def solve(folder, d, a, limit):
    start, peak, failure = time.monotonic(), 0, ''
    with (folder/'solver.log').open('wb') as fp:
        proc = subprocess.Popen([a.oplrun, 'main.mod'], cwd=folder, stdout=fp, stderr=subprocess.STDOUT)
        try:
            while proc.poll() is None:
                peak = max(peak, v1.working_set_bytes(proc))
                if a.memory_gib and peak > a.memory_gib*2**30:
                    failure = 'MEMORY_LIMIT'
                if time.monotonic()-start > limit+a.overhead:
                    failure = 'PROCESS_TIME_LIMIT'
                if failure:
                    proc.kill()
                    break
                time.sleep(.1)
        finally:
            if proc.poll() is None:
                proc.kill()
            proc.wait()
    result = dict(Status=failure or 'ERROR')
    if not failure and not proc.returncode and (folder/'raw.csv').exists():
        with (folder/'raw.csv').open(encoding='utf-8-sig') as fp:
            result.update(next(csv.DictReader(fp)))
    nodes = re.search(r'@@NODES=(\d+)', (folder/'solver.log').read_text(errors='replace'))
    if not a.lp and result.get('HasSolution') == 'true':
        result['checked_Cmax'] = verify(folder, d, result)
    return dict(nodes=nodes[1] if nodes else '', peak_memory_MiB=round(peak/2**20, 2), **result)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--instances', nargs='+', default=['base'], help='base (26), extended (34), all, or instance names')
    p.add_argument('--models', nargs='+', choices=list(MODELS), default=['MILP1', 'MILP1-LB', 'CP'])
    p.add_argument('--big-m', choices=['L', 'U'], default='L')
    p.add_argument('--tight-h', action='store_true', help='MILP3: H = min(sum of processing times, U - shortest assembly time)')
    p.add_argument('--window', action='store_true', help='MILP3: start-time windows derived from U, and Cmax <= U')
    p.add_argument('--lp', action='store_true', help='solve the continuous relaxation')
    p.add_argument('--root', action='store_true', help='stop after the root node')
    p.add_argument('--node-file', action='store_true', help='write CPLEX node files to disk')
    p.add_argument('--seeds', nargs='+', type=int, default=[1])
    p.add_argument('--threads', type=int, default=1)
    p.add_argument('--seconds', type=int, help='override the time limit of the manifest')
    p.add_argument('--overhead', type=int, default=600, help='additional wall time for model generation')
    p.add_argument('--memory-gib', type=float, default=20, help='sampled working-set limit on Windows, 0 disables it')
    p.add_argument('--oplrun')
    p.add_argument('--out', type=Path)
    p.add_argument('--smoke', action='store_true', help='all models on two tiny instances with known optima (7 and 17)')
    p.add_argument('--prepare', action='store_true', help='write the OPL files of every run without starting the solver')
    p.add_argument('--run', action='store_true')
    a = p.parse_args()
    if a.smoke:
        a.instances, a.models, a.seconds = list(SMOKE), list(MODELS), a.seconds or 60
    if a.window and not a.tight_h:
        p.error('--window needs --tight-h')
    if (a.window or a.tight_h) and 'MILP3' not in a.models:
        p.error('--tight-h and --window apply to MILP3 only')
    if a.lp and ('CP' in a.models or a.root):
        p.error('--lp applies to the MILP models and excludes --root')
    if a.window and a.big_m != 'U':
        p.error('--window needs --big-m U')
    names = []
    for x in a.instances:
        names += {'base': [k for k, v in CASES.items() if v['base']], 'extended': [k for k, v in CASES.items() if not v['base']], 'all': list(CASES)}.get(x, [x])
    a.oplrun = a.oplrun or shutil.which('oplrun') or json.loads((ROOT/'config.json').read_text(encoding='utf-8')).get('oplrun')
    dest = a.out or ROOT/'results'/time.strftime('revision_%Y%m%d_%H%M%S')
    rows = []
    for name in names:
        d = load(name)
        s = settings(name, d)
        limit = a.seconds or CASES[name]['limit']
        for seed in a.seeds:
            for model in a.models:
                print(name, model, 'seed', seed, 'limit', limit, 's', flush=True)
                if not (a.run or a.prepare):
                    continue
                folder = dest/f'{name}_{model}_{seed}'
                row = dict(instance=name, model=model, seed=seed, threads=a.threads, time_limit_s=limit, lp=int(a.lp), root=int(a.root), window=int(a.window),
                           **prepare(folder, model, d, s, a, seed, limit))
                if a.run:
                    row.update(solve(folder, d, a, limit))
                    print('  ', row['Status'], row.get('Objective', ''), flush=True)
                    if a.smoke and abs(float(row.get('Objective') or 0)-SMOKE[name][1]) > 1e-6:
                        sys.exit(f'Smoke test failed: {name} {model}')
                    rows.append(row)
                    with (dest/'runs.csv').open('w', newline='', encoding='utf-8-sig') as fp:
                        w = csv.DictWriter(fp, fieldnames=list(dict.fromkeys(k for r in rows for k in r)))
                        w.writeheader()
                        w.writerows(rows)
    if not (a.run or a.prepare):
        print('Plan only. Add --run to solve or --prepare to write the OPL files.')


if __name__ == '__main__':
    main()
