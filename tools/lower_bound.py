"""Recompute the bound used by the published MILP1-LB experiment."""
import argparse
from pathlib import Path
from instance_io import read_opl, read_txt, validate

def lower_bound(d):
    chains=[sum(t) for t in d['processing_time']]
    def loads(jobs):
        return [sum(d['processing_time'][i][j] for i in jobs for j,k in enumerate(d['machine_route'][i]) if k==machine)
                for machine in range(1,d['n_machines']+1)]
    release=[]
    for p in range(1,d['n_products']+1):
        jobs=[i for i,v in enumerate(d['job_to_product']) if v==p]
        release.append(max(max(chains[i] for i in jobs),max(loads(jobs))/d['n_factories']))
    order=sorted(range(d['n_products']),key=lambda p:(release[p],p))
    tail=max(release[order[u]]+sum(d['assembly_time'][order[v]] for v in range(u,len(order))) for u in range(len(order)))
    return max(max(chains),max(loads(range(d['n_jobs'])))/d['n_factories'],tail)

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    args = parser.parse_args()
    reader = read_txt if args.input.suffix.lower() == '.txt' else read_opl
    data = validate(reader(args.input), require_nonempty=True)
    print(f'lower_bound = {lower_bound(data)};')
