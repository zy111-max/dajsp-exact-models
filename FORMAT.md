# Solver-independent TXT format, version 1.0

Each instance is a UTF-8, whitespace-separated integer file with no comments.
Blank lines may be ignored. It contains `1 + n_jobs + n_products` nonempty lines.

## Header

```text
n_jobs n_machines n_factories n_products
```

The four numbers are, in order: jobs, machines per processing factory,
processing factories, and products. There is one additional assembly machine.

## Job lines (n_jobs lines, ordered by job ID 1..n_jobs)

```text
n_ops machine_1 duration_1 machine_2 duration_2 ... machine_n_ops duration_n_ops
```

Pairs are ordered by the job's technological route, **not** sorted by machine ID.
All machine IDs are 1-based. Each duration is a positive integer. Machines do not
repeat within one job. Job lines may contain different operation counts.

## Product lines (n_products lines)

```text
product_id assembly_duration n_component_jobs job_id_1 ... job_id_n_component_jobs
```

Every job occurs in exactly one product line. For archival fidelity, zero component
jobs are allowed by this format: DAM06 product 2 has that property in the original
data. Strict DAJSP experiments requiring nonempty products must flag this case;
the converter does not silently repair it.
Product and job IDs are 1-based; assembly duration is a positive integer.
Product line order does not prescribe the assembly schedule.

## Example: DAM01

The header is `5 5 2 2`.
Its first job line is `5 3 82 5 15 1 4 4 95 2 36`:
job 1 visits machines 3, 5, 1, 4 and 2, with respective durations
82, 15, 4, 95 and 36. Product 1's line is `1 140 2 2 4`:
its assembly duration is 140 and its component jobs are 2 and 4.

## Mapping to original OPL fields

| TXT component | Original OPL field |
|---|---|
| Header | n_jobs, n_machines, n_factories, n_products |
| Machine-duration pairs | machine_route[i][j], processing_time[i][j] |
| Operation count in each job line | Length of that job's route (n_ops_per_job in the original fixed-length files) |
| Product membership | job_to_product[i] |
| Assembly duration | assembly_time[p] |

Factory assignment, operation start times and assembly order are decisions,
so they are deliberately not specified in the input files.
