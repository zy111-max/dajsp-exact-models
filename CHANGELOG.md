# Changelog

## v1.1.0 — 2026-12-20

- Adds `revision/`: instances A2, DAE and DAEP (34), the model files of the additional experiments, their runner, 984 run records, feasible and best schedules of all 60 instances, model sizes, formula–code map and offline verification (`python revision/verify_revision.py`).
- `python revision/paper_tables.py` recomputes tables 3 and 5–8 of the revised manuscript.
- Models, runner, configuration and the 26 instances of v1.0.0 are unchanged.

## v1.0.0 — 2026-10-22

- First public code release: MILP1, MILP2, MILP3, MILP4, MILP1-LB and CP.
- Includes the offline sequential runner and dataset v1.1.0 inputs.
- Model/configuration/input signature matches completed run `20261021_091450`.
- Adds portable Python launchers, bilingual documentation, lower-bound calculation and offline integrity verification.
