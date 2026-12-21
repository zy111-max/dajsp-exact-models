"""Offline verification of the revision data: hashes, instances, bounds, schedules, generator and paper tables (no solver needed)."""
import csv
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(ROOT/'tools'), str(HERE/'tools')]
from instance_io import read_opl, read_txt, validate
from lower_bound import lower_bound
from schedule_check import check


def require(ok, message):
    if not ok:
        sys.exit(message)


hashes = json.loads((HERE/'checksums.json').read_text(encoding='utf-8'))
for name, value in hashes.items():
    require(hashlib.sha256((HERE/name).read_bytes()).hexdigest() == value, f'File changed or corrupted: {name}')
files = {r['instance']: ROOT/r['data_file'] for r in csv.DictReader((ROOT/'instances/manifest.csv').open(encoding='utf-8-sig', newline=''))}
rows = list(csv.DictReader((HERE/'instances/manifest.csv').open(encoding='utf-8-sig', newline='')))
require(len(rows) == 34, 'Expected 34 extended instances')
for r in rows:
    path = files[r['instance']] = HERE/r['data_file']
    d = validate(read_opl(path), require_nonempty=True)
    require(d == read_txt(HERE/'instances/txt'/f"{r['instance']}.txt"), f"OPL/TXT mismatch: {r['instance']}")
    require(hashlib.sha256(path.read_bytes()).hexdigest() == r['sha256'], 'Manifest hash mismatch')
    stored = float(re.search(r'lower_bound\s*=\s*([0-9.]+)', (HERE/r['bound_file']).read_text()).group(1))
    require(abs(lower_bound(d)-stored) < 1e-8 and abs(stored-float(r['LB0'])) < 1e-8, 'Lower bound mismatch')
    require(int(r['time_limit_s']) == min(3600, d['n_factories']*d['n_products']*sum(map(len, d['processing_time']))), 'Time-limit mismatch')
upper, best = (json.loads((HERE/'experiments'/f).read_text(encoding='utf-8')) for f in ('upper_bounds.json', 'best_schedules.json'))
require(len(files) == 60 and len({p.read_bytes() for p in files.values()}) == 60, 'Expected 60 unique inputs')
require(set(best) == set(files), 'Missing best schedules')
with (HERE/'experiments/runs.csv').open(encoding='utf-8-sig') as fp:
    extended = [r for r in csv.DictReader(fp) if r['experiment'] == 'extended']
require(len(extended) == 204 and len({(r['instance'], r['model']) for r in extended}) == 204, 'Extension runs incomplete')
for name, path in files.items():
    d = validate(read_opl(path), require_nonempty=True)
    check(d, upper[name]['U'], upper[name]['operations'], upper[name]['assembly'])
    check(d, best[name]['makespan'], best[name]['operations'], best[name]['assembly'])
    require(lower_bound(d) <= best[name]['makespan'] <= upper[name]['U'], f'Bounds out of order: {name}')
print(f'Passed: {len(hashes)} file hashes, {len(rows)} extended instances, {len(files)+len(best)} schedules of {len(files)} distinct instances.')
for command in (['tools/generate_instances.py', '--check'], ['paper_tables.py', '--check']):
    require(subprocess.run([sys.executable, str(HERE/command[0]), command[1]]).returncode == 0, command[0])
