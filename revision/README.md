# Revision experiments (v1.1.0)

Additional instances, models, run records and schedules for the revised manuscript. The v1.0.0 files in the repository root are unchanged.
中文说明见下半部分。

| Path | Content |
|---|---|
| `instances/` | 34 extended instances in OPL and TXT format, their lower bounds and `manifest.csv`: A2 (DA01–DA10 with doubled assembly times), DAE01–DAE12 (20 or 30 jobs, 15 machines, 2 or 3 factories, 5 products), DAEP01–DAEP12 (processing data of DAE01, DAE04, DAE07, DAE10 with other product compositions and assembly times). DAEP07 = DAE07 and DAEP10 = DAE10 |
| `models/` | MILP1–MILP4 and CP with the big-M value, the time range and the lower bound as inputs. MILP1 with `target = LB0` is MILP1-LB |
| `run_revision.py` | Runner; `--smoke --run` solves two tiny instances with known optima (7 and 17) |
| `experiments/runs.csv` | 984 runs with all settings (threads, seed, time limit, M, H, U), status, objective, bound, times, nodes, model size and memory |
| `experiments/reference_runs_v1.csv` | The 156 runs of v1.0.0 (26 instances, 6 models) |
| `experiments/upper_bounds.json`, `best_schedules.json` | Feasible schedule giving `U`, and best schedule found, for each of the 60 instances |
| `experiments/model_sizes.csv` | Model sizes reported by the solver |
| `paper_tables.py` | Recomputes tables 3 and 5–8 of the paper from the records; `--check` compares with the printed values |
| `verify_revision.py` | File hashes, OPL/TXT equality, lower bounds, all schedules, regenerated instances and paper tables. Python only, no solver |
| `tools/` | Instance generator, upper-bound heuristic and schedule checker |
| `docs/formula_code_map.md` | Equations of the paper and their place in the code |

```text
python revision/verify_revision.py
python revision/paper_tables.py
python revision/run_revision.py --smoke --run
```

`experiment` in `runs.csv`: `seeds` (v1.0.0 models MILP1 and MILP1-LB, seeds 1–5), `lp_L`/`lp_U` (continuous relaxation with M = L or U), `root_L`/`root_U` (root node only), `milp3_tight_h` and `milp3_window` (MILP3 with a tightened time range, without and with start-time windows), `extended` (34 extended instances). On the extended instances MILP1 and MILP1-LB use M = L; MILP2–MILP4 use M = U, and MILP3 also uses the start-time windows. The gap tolerance of these runs is 0. The thread count differs between batches and is listed for every run, so times should be compared only between runs with the same setting. Two MILP4 runs (DAE01, DAEP12) were repeated with node files on disk because the first attempt reached the memory guard; the repeated runs are listed. `MILP1.mod` is the file used in the experiments without switches that are not used in the paper; with the published settings both generate the same model.

## 中文说明

本目录为修改稿补充实验的算例、模型、运行记录和调度方案，仓库根目录的 v1.0.0 文件保持不变。

- `instances/`：34 个扩展算例（OPL 与 TXT 两种格式）、下界及清单。A2 组将 DA01～DA10 的装配时间加倍；DAE01～DAE12 为规模更大的算例；DAEP01～DAEP12 沿用 DAE01、DAE04、DAE07、DAE10 的加工数据，改变产品组成和装配时间，其中 DAEP07、DAEP10 分别与 DAE07、DAE10 相同。
- `models/`：补充实验所用的 MILP1～MILP4 与 CP 模型，大 M、时间范围和下界由输入给出；`target` 取综合下界时即为 MILP1-LB。
- `experiments/runs.csv`：984 次求解的全部参数设置与结果；`reference_runs_v1.csv`：v1.0.0 的 156 次求解；`upper_bounds.json`、`best_schedules.json`：60 个算例的可行上界调度与最好调度；`model_sizes.csv`：模型规模。
- `paper_tables.py`：由公开记录重新计算论文表 3、表 5～表 8；`verify_revision.py`：不需要求解器的完整性校验。
- `docs/formula_code_map.md`：论文公式与代码的逐式对照。

各批次的线程数不同，已在 `runs.csv` 中逐次列出，求解时间只宜在相同设置下比较。
