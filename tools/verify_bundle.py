"""Verify published hashes, OPL/TXT equivalence, bounds and time limits offline."""
import csv
import hashlib
import json
import re
from pathlib import Path
from instance_io import read_opl, read_txt, validate
from lower_bound import lower_bound

ROOT = Path(__file__).resolve().parents[1]

def require(condition, message):
    if not condition:
        raise SystemExit(message)

def main():
    checksums = json.loads((ROOT/'metadata/checksums.json').read_text(encoding='utf-8'))
    for name, expected in checksums.items():
        actual = hashlib.sha256((ROOT/name).read_bytes()).hexdigest()
        require(actual == expected, f'File changed or corrupted: {name}')
    with (ROOT/'instances/manifest.csv').open(encoding='utf-8-sig', newline='') as stream:
        rows = list(csv.DictReader(stream))
    require(len(rows) == 26 and len({r['instance'] for r in rows}) == 26, 'Expected 26 unique instances')
    for row in rows:
        opl = ROOT/row['data_file']
        data = validate(read_opl(opl), require_nonempty=True)
        require(data == read_txt(ROOT/'instances/txt'/f"{row['instance']}.txt"), f"OPL/TXT mismatch: {row['instance']}")
        require(hashlib.sha256(opl.read_bytes()).hexdigest() == row['sha256'], 'Manifest hash mismatch')
        value = lower_bound(data)
        stored = float(re.search(r'lower_bound\s*=\s*([0-9.]+)', (ROOT/row['bound_file']).read_text()).group(1))
        require(abs(value-stored) < 1e-8 and abs(value-float(row['LB0'])) < 1e-8, 'Lower bound mismatch')
        limit = data['n_factories'] * data['n_products'] * sum(map(len, data['processing_time']))
        require(limit == float(row['time_limit_s']), 'Time-limit mismatch')
    print(f'Passed: {len(checksums)} file hashes, 26 OPL/TXT pairs, 26 lower bounds and time limits.')

if __name__ == '__main__':
    main()
