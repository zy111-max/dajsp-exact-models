"""Lossless DAJSP OPL/TXT conversion using only the Python standard library."""
import argparse
import ast
import json
import re
from pathlib import Path

FIELDS = ('n_jobs', 'n_machines', 'n_factories', 'n_products',
          'processing_time', 'machine_route', 'job_to_product', 'assembly_time')


def validate(d, require_nonempty=False):
    for key in ('n_jobs', 'n_machines', 'n_factories', 'n_products'):
        if type(d[key]) is not int or d[key] <= 0:
            raise ValueError(f'{key} must be a positive integer')
    n, m, p = d['n_jobs'], d['n_machines'], d['n_products']
    if len(d['processing_time']) != n or len(d['machine_route']) != n:
        raise ValueError('Incorrect number of job rows')
    for i, (times, route) in enumerate(zip(d['processing_time'], d['machine_route']), 1):
        if not 1 <= len(times) <= m or len(route) != len(times):
            raise ValueError(f'Invalid operation count for job {i}')
        if any(type(t) is not int or t <= 0 for t in times):
            raise ValueError(f'Invalid processing time for job {i}')
        if any(type(k) is not int or not 1 <= k <= m for k in route):
            raise ValueError(f'Invalid machine ID for job {i}')
        if len(set(route)) != len(route):
            raise ValueError(f'Repeated machine in job {i}')
    if len(d['job_to_product']) != n or any(type(x) is not int or not 1 <= x <= p for x in d['job_to_product']):
        raise ValueError('Each job must belong to exactly one valid product')
    if require_nonempty and set(d['job_to_product']) != set(range(1, p + 1)):
        raise ValueError('An empty product violates the strict nonempty-product assumption')
    if len(d['assembly_time']) != p or any(type(t) is not int or t <= 0 for t in d['assembly_time']):
        raise ValueError('Invalid assembly durations')
    return d


def read_opl(path):
    text = Path(path).read_text(encoding='utf-8-sig')
    text = re.sub(r'/\*.*?\*/', '', text, flags=re.S)
    text = re.sub(r'//[^\n]*', '', text)
    found = {}
    for match in re.finditer(r'\b(\w+)\s*=\s*(\[[\s\S]*?\]|\d+)\s*;', text):
        key, value = match.groups()
        if key in found:
            raise ValueError(f'Duplicate assignment: {key}')
        found[key] = ast.literal_eval(value)
    missing = set(FIELDS) - found.keys()
    if missing:
        raise ValueError(f'Missing fields: {sorted(missing)}')
    d = validate({key: found[key] for key in FIELDS})
    if 'n_ops_per_job' in found and any(len(row) != found['n_ops_per_job'] for row in d['processing_time']):
        raise ValueError('n_ops_per_job disagrees with operation rows')
    return d


def write_txt(d, path):
    validate(d)
    lines = [' '.join(str(d[key]) for key in FIELDS[:4])]
    for route, times in zip(d['machine_route'], d['processing_time']):
        row = [len(route)]
        for machine, duration in zip(route, times):
            row.extend((machine, duration))
        lines.append(' '.join(map(str, row)))
    for product, duration in enumerate(d['assembly_time'], 1):
        jobs = [i for i, p in enumerate(d['job_to_product'], 1) if p == product]
        lines.append(' '.join(map(str, [product, duration, len(jobs), *jobs])))
    Path(path).write_text('\n'.join(lines) + '\n', encoding='utf-8', newline='\n')


def read_txt(path):
    lines = [line.strip() for line in Path(path).read_text(encoding='utf-8-sig').splitlines() if line.strip()]
    rows = [list(map(int, line.split())) for line in lines]
    if not rows or len(rows[0]) != 4:
        raise ValueError('Header must contain: n_jobs n_machines n_factories n_products')
    n, m, f, p = rows[0]
    if min(n, m, f, p) <= 0 or len(rows) != 1 + n + p:
        raise ValueError('Invalid dimensions or number of rows')
    d = dict(zip(FIELDS[:4], rows[0]))
    d.update(processing_time=[], machine_route=[], job_to_product=[0] * n, assembly_time=[0] * p)
    for row in rows[1:1 + n]:
        if not row or len(row) != 1 + 2 * row[0]:
            raise ValueError('Job row must contain n_ops followed by machine-duration pairs')
        d['machine_route'].append(row[1::2])
        d['processing_time'].append(row[2::2])
    seen = set()
    for row in rows[1 + n:]:
        if len(row) < 3 or len(row) != 3 + row[2]:
            raise ValueError('Invalid product row')
        product, duration, count = row[:3]
        if not 1 <= product <= p or product in seen or count < 0:
            raise ValueError('Invalid or repeated product ID')
        seen.add(product)
        d['assembly_time'][product - 1] = duration
        for job in row[3:]:
            if not 1 <= job <= n or d['job_to_product'][job - 1] != 0:
                raise ValueError('Invalid or repeated component job')
            d['job_to_product'][job - 1] = product
    return validate(d)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('--to-txt', type=Path, help='Convert an OPL .dat file to the documented TXT format')
    parser.add_argument('--strict-nonempty', action='store_true', help='Reject legacy inputs containing an empty product')
    args = parser.parse_args()
    if args.to_txt:
        source = read_opl(args.input)
        validate(source, require_nonempty=args.strict_nonempty)
        write_txt(source, args.to_txt)
        if read_txt(args.to_txt) != source:
            raise ValueError('Round-trip validation failed')
        print(f'Converted and verified: {args.to_txt}')
    else:
        print(json.dumps(validate(read_txt(args.input), require_nonempty=args.strict_nonempty), ensure_ascii=False, indent=2))
