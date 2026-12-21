# Revision experiments · 60 distinct inputs

**Paper sample: 60 distinct instances.** DAEP07 and DAEP10 replace the duplicate inputs in [the previous version](https://github.com/zy111-max/dajsp-exact-models/tree/db501a77d9db5b33b8c067523af3ec166ad605b8/revision). All six models were rerun on each replacement. DAE07 and DAE10 retain their verified historical reference schedules (1367 and 1115). They came from the prior identical inputs. The current DAEP07 and DAEP10 have separate reference values of 1544 (best known) and 1189 (optimal).

[Per-instance data](experiments/paper_cases.csv) give the group, reference makespan R, bounds, relative gaps, assembly load ratio, Table 8 inclusion flag and model performance. Times are seconds, blank if missing. Base MILP1 and MILP1-LB use the median of five times and proof in at least three runs. DA10's one timeout is the maximum observation. Table 8 uses 50 pairs and reports differences in seconds, the script uses milliseconds. Excluding DA10 gives 28 faster and 21 slower runs with two-sided p-values 0.392 and 0.815. Regenerate the CSV with `python revision/paper_tables.py --csv analysis.csv`.

| ID | Jobs × machines | Factories | Assembly times | ρ | LB0 | Feasible U |
|---|---|---|---|---|---|---|
| DAEP07 | 30 × 15 | 2 | 168, 195, 60, 6, 192 | 0.7514 | 1485 | 1630 |
| DAEP10 | 30 × 15 | 3 | 104, 82, 33, 99, 92 | 0.7537 | 1180 | 1351 |

Each assembly time is multiplied by 1.5 and rounded to nearest, ties to even. Processing times, routes and product membership are fixed within each DAEP triplet. The 0.75 group is separate from the 0.5 group. The new U values come from checked feasible schedules (25 s heuristic, seed 1). Use two threads, seed 1 and 3600 s per model.

```
python revision/run_revision.py --instances DAEP07 DAEP10 --models MILP1 MILP1-LB CP --threads 2 --run
python revision/run_revision.py --instances DAEP07 DAEP10 --models MILP2 MILP4 --threads 2 --big-m U --run
python revision/run_revision.py --instances DAEP07 DAEP10 --models MILP3 --threads 2 --big-m U --tight-h --window --run
```

新版共 60 个不同输入。DAEP07、DAEP10 保留同组加工时间、工艺路线与产品构成，装配时间扩大至原来的 1.5 倍，恰好半整数时取最近偶数。上表列出新下界及经验证的可行上界。旧输入及结果见历史版本。12 项补跑均已完成。正文统计 26 个基准算例和 34 个扩展算例。DAE07、DAE10 的参考值 1367、1115 来自历史同一输入的可行排程。新版 DAEP07 的已知最好可行值为 1544，DAEP10 的最优值为 1189。表 8 仅计入两模型均证优的 50 对，剔除 DA10 后为 28 快、21 慢。

Additional instances, models, run records and schedules for the revised manuscript. The v1.0.0 files in the repository root are unchanged.
中文说明见下半部分。

| Path | Content |
|---|---|
| `instances/` | 34 extended instances in OPL and TXT format, their lower bounds and `manifest.csv`: A2 (DA01–DA10 with doubled assembly times), DAE01–DAE12 (20 or 30 jobs, 15 machines, 2 or 3 factories, 5 products), DAEP01–DAEP12 (processing data of DAE01, DAE04, DAE07, DAE10 with other product compositions and assembly times). DAEP07 and DAEP10 use the new loads above |
| `models/` | MILP1–MILP4 and CP with the big-M value, the time range and the lower bound as inputs. MILP1 with `target = LB0` is MILP1-LB |
| `run_revision.py` | Runner; `--smoke --run` solves two tiny instances with known optima (7 and 17) |
| `experiments/runs.csv` | 984 runs with all settings (threads, seed, time limit, M, H, U), status, objective, bound, times, nodes, model size and memory |
| `experiments/reference_runs_v1.csv` | The 156 runs of v1.0.0 (26 instances, 6 models) |
| `experiments/upper_bounds.json`, `best_schedules.json` | Feasible schedule giving `U`, for all 60 inputs and best schedules for 60 inputs |
| `experiments/da09_stages.csv` | Stages of the DA09 runs with seeds 1–5, read from the solver logs |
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

`experiment` in `runs.csv`: `seeds` (v1.0.0 models MILP1 and MILP1-LB, seeds 1–5), `lp_L`/`lp_U` (continuous relaxation with M = L or U), `root_L`/`root_U` (root node only), `milp3_tight_h` and `milp3_window` (MILP3 with a tightened time range, without and with start-time windows), `extended` (34 completed extension inputs). On the extended instances MILP1 and MILP1-LB use M = L; MILP2–MILP4 use M = U, and MILP3 also uses the start-time windows. The gap tolerance of these runs is 0. The thread count differs between batches and is listed for every run, so times should be compared only between runs with the same setting. Two MILP4 runs (DAE01, DAEP12) were repeated with node files on disk because the first attempt reached the memory guard; the repeated runs are listed. `MILP1.mod` is the file used in the experiments without switches that are not used in the paper; with the published settings both generate the same model.

Notes on reading the records:

- The `seeds` runs used the v1.0.0 files `models/MILP1.mod` and `models/MILP1_LB.mod` (14 threads, relative and absolute gap tolerance 0). `run_revision.py --seeds` only selects the random seeds and always reads `revision/models/`; the integer models are equivalent, but the order of variables and constraints differs, so node counts and times need not repeat.
- `M` is the big-M value that was used. `U` is the upper bound stored with a run; in runs with `big_m = L` it did not enter the model and may be an earlier, weaker bound (for example DA09 in `lp_L`).
- `experiments/da09_stages.csv` splits the ten DA09 runs of the `seeds` group at the first time the optimal value 1929 was logged: lower bound and nodes at that time, remaining nodes and time, and the binary variables left after the restart.
- Not included: the symmetry checks of the continuous relaxations and the stepwise strengthening tests mentioned in the response to the reviewers.

## 中文说明

本目录为修改稿补充实验的算例、模型、运行记录和调度方案，仓库根目录的 v1.0.0 文件保持不变。

- `instances/`：34 个扩展算例（OPL 与 TXT 两种格式）、下界及清单。A2 组将 DA01～DA10 的装配时间加倍；DAE01～DAE12 为规模更大的算例；DAEP01～DAEP12 沿用 DAE01、DAE04、DAE07、DAE10 的加工数据，改变产品组成和装配时间，其中 DAEP07、DAEP10 的装配负荷比约为 0.75。
- `models/`：补充实验所用的 MILP1～MILP4 与 CP 模型，大 M、时间范围和下界由输入给出；`target` 取综合下界时即为 MILP1-LB。
- `experiments/runs.csv`：984 次求解的全部参数设置与结果；`reference_runs_v1.csv`：v1.0.0 的 156 次求解；`upper_bounds.json`、`best_schedules.json`：60 个算例的可行上界调度与 60 个算例的最好调度；`model_sizes.csv`：模型规模。
- `paper_tables.py`：由公开记录重新计算论文表 3、表 5～表 8；`verify_revision.py`：不需要求解器的完整性校验。
- `docs/formula_code_map.md`：论文公式与代码的逐式对照。

各批次的线程数不同，已在 `runs.csv` 中逐次列出，求解时间只宜在相同设置下比较。

- `seeds` 组使用仓库根目录 `models/` 下的 v1.0.0 模型 MILP1 与 MILP1_LB（14 线程，相对与绝对间隙容差均为 0）。`run_revision.py --seeds` 只选择随机种子，始终读取 `revision/models/`；两套整数模型等价，但变量与约束的生成顺序不同，节点数和耗时不一定重现。
- `M` 为实际使用的大 M；`big_m = L` 的记录中，`U` 未进入模型，可能是较早的较弱上界（如 `lp_L` 中的 DA09）。
- `experiments/da09_stages.csv` 按首次记录最优值 1929 的时刻划分 DA09 的 10 次求解：当时的下界与节点数、其后的节点数与耗时，以及重启后剩余的二元变量数。
- 未包含线性松弛的对称性对照试验和回复信中提到的逐步强化试验。
