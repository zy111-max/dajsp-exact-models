"""Independent feasibility check of a complete schedule against the instance data (indices are one-based)."""
from collections import defaultdict


def check(d, makespan, operations, assembly):
    """operations: [job, operation, machine, factory, start, end]; assembly: [product, start, end]."""
    def require(valid, message):
        if not valid:
            raise ValueError(message)
    T, R, P, A = (d[k] for k in ('processing_time', 'machine_route', 'job_to_product', 'assembly_time'))
    require(len(operations) == sum(map(len, T)) and len(assembly) == len(A), 'Incomplete schedule')
    jobs, machines = {}, defaultdict(list)
    for i, j, k, f, s, e in operations:
        require(1 <= i <= len(T) and 1 <= j <= len(T[i-1]) and 1 <= f <= d['n_factories'] and (i, j) not in jobs, 'Invalid operation')
        require(k == R[i-1][j-1] and s >= 0 and e-s == T[i-1][j-1], 'Wrong machine, start time or duration')
        jobs[i, j] = f, s, e
        machines[f, k].append((s, e))
    for (i, j), (f, s, _) in jobs.items():
        if j > 1:
            require(f == jobs[i, j-1][0] and s >= jobs[i, j-1][2], 'Factory or route violated')
    require(sorted(p for p, _, _ in assembly) == list(range(1, len(A)+1)), 'Invalid products')
    for p, s, e in assembly:
        require(e-s == A[p-1] and all(jobs[i, len(T[i-1])][2] <= s for i, v in enumerate(P, 1) if v == p), 'Product started before its jobs were completed')
        machines[0, 0].append((s, e))
    for intervals in machines.values():
        intervals.sort()
        require(all(b <= c for (_, b), (c, _) in zip(intervals, intervals[1:])), 'Machine overlap')
    require(max(e for _, _, e in assembly) == makespan, 'Makespan mismatch')
