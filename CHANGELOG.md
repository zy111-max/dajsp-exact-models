# Changelog

## 60 distinct instances and updated results

- Replace DAEP07 and DAEP10 with distinct assembly loads. Include all 12 new runs, verified schedules and recomputed tables for the expanded sample. The previous files remain available at db501a7.

## v1.1.1 — 2026-12-20

- Corrects `revision/docs/formula_code_map.md`: names of the product ordering variables in MILP2 and MILP3, completion-time constraints of MILP4, time windows of MILP3, model files of the five-seed runs.
- Adds `revision/experiments/da09_stages.csv` and notes on reading the run records. Models, instances and run records are unchanged.

## v1.1.0 — 2026-12-20

- Adds `revision/`: instances A2, DAE and DAEP (34), the model files of the additional experiments, their runner, 984 run records, feasible and best schedules of all 60 instances, model sizes, formula–code map and offline verification (`python revision/verify_revision.py`).
- `python revision/paper_tables.py` recomputes tables 3 and 5–8 of the revised manuscript.
- Models, runner, configuration and the 26 instances of v1.0.0 are unchanged.

## v1.0.0 — 2026-10-22

- First public code release: MILP1, MILP2, MILP3, MILP4, MILP1-LB and CP.
- Includes the offline sequential runner and dataset v1.1.0 inputs.
- Model/configuration/input signature matches completed run `20261021_091450`.
- Adds portable Python launchers, bilingual documentation, lower-bound calculation and offline integrity verification.
