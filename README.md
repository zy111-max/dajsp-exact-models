# DAJSP exact models

Four mixed integer linear programming (MILP) formulations, a lower-bound-strengthened MILP model, and a constraint programming (CP) model for the distributed assembly job-shop scheduling problem (DAJSP).

[中文说明](README_zh.md) · [Models](models) · [Data format](FORMAT.md) · [Reference configuration](metadata/reference_run.json)

**60 distinct inputs. DAEP07 and DAEP10 have been replaced. Their 12 runs are pending and are excluded from the current records. See [revision notes](revision/README.md).** Release v1.1.0 adds the folder [`revision/`](revision): 34 extended instances, the models with adjustable big-M values and time windows, 972 retained run records with all settings, feasible upper bounds for all 60 instances, the formula–code map and a script that recomputes the result tables of the paper. The v1.0.0 files described below are unchanged. Model files, the Python experiment runner, and input files preserve the snapshot used for the completed `20261021_091450` experiment (26 instances × 6 models, one run per pair). Release packaging replaces user-specific launch paths and adds documentation and offline validation. No solver binaries are included.

## Models

| Label | File | Processing-stage formulation |
|---|---|---|
| MILP1 | `models/MILP1.mod` | Pairwise operation precedence |
| MILP2 | `models/MILP2.mod` | Machine positions |
| MILP3 | `models/MILP3.mod` | Discrete time indices |
| MILP4 | `models/MILP4.mod` | Immediate predecessor/successor relationships |
| MILP1-LB | `models/MILP1_LB.mod` | MILP1 plus `Cmax >= lower_bound` |
| CP | `models/CP.mod` | Mandatory/optional intervals and sequences |

All MILP models use pairwise product precedence at assembly. The CP model uses the CP Optimizer built-ins `alternative`, `presenceOf`, `endBeforeStart`, `noOverlap` and `endOf`. Source variable names are retained from the tested implementation; manuscript notation may differ. Comments inside model files are preserved historical comments, not updated performance claims.

## Requirements and quick start

- Windows 11, 64-bit, is the tested execution environment.
- Python 3.10+ with the standard library only; the reference experiment used Python 3.12.
- A working installation of IBM ILOG CPLEX Optimization Studio with OPL and CP Optimizer. Reference version: **22.1.0.0**. Install it separately; it is not distributed here.

Download the release ZIP and extract it. Open a terminal in this directory. The following integrity check needs only Python and uses no network:

```text
python tools/verify_bundle.py
```

Then edit `oplrun` in `config.json` to your local `oplrun.exe` location if needed. The bundled path is the standard Windows installation path. The checksum check describes the original release; run it before making local configuration changes.

```text
python run_experiments.py --preflight
python run_experiments.py --smoke
python run_experiments.py --models MILP1 MILP1-LB CP --instances DAM06
python run_experiments.py
```

The smoke test solves a separate tiny instance with all six models; the known optimal makespan is **7**. It is not part of the 26 benchmark instances. On Windows, `check_only.bat`, `smoke_test.bat` and `run_all.bat` are equivalent launchers; install Python and make `py` or `python` available first.

After dependencies and this bundle are present, experiment execution is entirely offline. The full suite is sequential and may take hours. MILP3 can reach the configured memory limit. Outputs are written to a fresh `results/run_/YYYYMMDD_HHMMSS` folder. Smoke outputs go to `results/smoke_/...`.

To resume an interrupted experiment, use the same configuration and command options, plus its existing output folder:

```text
python run_experiments.py --resume "results/run_/YYYYMMDD_HHMMSS"
```

## Inputs, bounds and provenance

`instances/opl/` contains ready-to-run OPL input, `instances/txt/` the equivalent solver-independent data, and `instances/bounds/` the extra MILP1-LB inputs. `instances/manifest.csv` gives input hashes, dimensions, bounds and time limits. The authoritative data history is maintained in [dajsp-benchmark-instances v1.1.0](https://github.com/zy111-max/dajsp-benchmark-instances/releases/tag/v1.1.0).

DAM06 uses the approved correction assigning job 2 to product 2; DA09 uses the three-product Ta09-based instance. All products are nonempty. The 26 released cases have a common operation count per job and visit every machine exactly once. The OPL model interfaces retain this common-count representation; the TXT reader supports shorter routes, but unequal operation counts per job require adapting the OPL models before solving such new data.

Recompute a bound without the solver:

```text
python tools/lower_bound.py instances/opl/DAM06.dat
```

The bound combines job-chain lengths, machine loads divided by the number of factories, and assembly tail loads ordered by product release lower bounds. A product release bound is the maximum of its component job chains and per-machine component loads divided by the number of factories. For products ordered by this release bound, the tail term is the release bound of a product plus the assembly durations of that product and all later products. The maximum also includes the global job-chain and machine-load bounds. The utility uses the same calculation as the experiment preparation and verifies against all 26 stored values.

## Experimental controls and output interpretation

- Per-instance solve limit: factories × products × total processing operations, **100–1350 seconds**. All six models use the same limit for each instance.
- CPLEX `threads=0` (automatic); CP workers use the solver default (automatic). The reference CP run reported 16 effective workers.
- Reference machine: Intel Core Ultra 9 285H, nominal 32 GB RAM, 64-bit Windows 11.
- The Windows process working-set cap is **20 GiB**. A 600-second pre-solve generation watchdog and a total process watchdog of 600 + solve limit + 60 seconds are used. The working-set guard is Windows-specific.
- `Generate_s` measures OPL generation; `Solve_s` measures the wall-clock solve call, excluding prior input reading/generation and including processing inside the solve call; `Process_s` measures the whole solver process.
- `NBV`: binary variables; `NV`: all extracted variables; `NCV`: continuous variables; `NC`: constraints; `NN`: nonzero coefficients. CP `NI`, `NS`, `NC` are solver-reported interval variables, sequences and constraints, including implicit constraints as reported by the solver.
- `OPTIMAL`, `FEASIBLE`, `NO_FEASIBLE`, `INFEASIBLE`, `MEMORY_LIMIT`, `GENERATION_TIME_LIMIT`, `PROCESS_TIME_LIMIT` and `ERROR` are distinct. Optimal status follows solver tolerances. A resource limit or absent completed record is not an infeasibility proof.
- `summary.csv` averages time only over optimal runs. When solved subsets differ, those means are not full-suite comparisons. The lower-bound report uses matched optimal pairs. Hardware and solver settings affect timing; the reference experiment used one run per pair.

## Versioning and rights

The revised manuscript uses v1.1.0; the first submission used v1.0.0.

Use a fixed release or commit in the paper: [v1.0.0](https://github.com/zy111-max/dajsp-exact-models/releases/tag/v1.0.0). No DOI is claimed. `metadata/checksums.json` records release file hashes; `metadata/reference_run.json` records the input/model/configuration signature verified against the completed experiment. The reference run's private working paths, manuscript, and full execution logs are not included.

No separate reuse license has been specified. IBM solver software remains subject to its own licensing terms. Dataset provenance and the preserved original files are documented in the companion data repository.
