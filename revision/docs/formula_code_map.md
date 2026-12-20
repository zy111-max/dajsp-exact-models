# 论文公式与 OPL 代码对照 / Formula–code map

公式编号对应修改稿。`models/` 为 v1.0.0 模型，保持不变；`revision/models/` 为补充实验所用模型。两者描述同一组模型，差异如下。
Equation numbers refer to the revised manuscript. `models/` holds the unchanged v1.0.0 files, `revision/models/` the files of the additional experiments.

| 论文 | `models/`（v1.0.0） | `revision/models/` |
|---|---|---|
| 大 M：`L` 为全部加工时间与装配时间之和，`U` 为可行上界 | 模型内计算，取 `L`；MILP3 的装配约束取 `L+1` | 由输入给出，`--big-m L` 或 `--big-m U` |
| 式（4）（5）`Y`，`i<i'` 且两道工序在同类机器上加工 | `Y_seq = 1 − Y`：`Y_seq=0` 表示 `(i1,j1)` 先于 `(i2,j2)`（源文件注释的方向与约束相反，以本表为准） | `Y` 与论文一致，`Y=1` 表示前者先加工 |
| 式（6）工件完工 `CJ_i` | MILP1 及其强化版用 `C[i]`，MILP2 用 `C_i[i]`，仅对末工序。MILP4 的 `Cjob[i]` 对每道工序建立下限，由式（3）知前序行冗余 | 同左，整数模型和纯 LP 松弛均等价 |
| 式（8）（9）`Z`，`p<p′` | MILP1 及其强化版用 `W`，MILP2 用 `Order_pp`，MILP3 用 `Z_assembly`，MILP4 用 `Z`。仅 `p1<p2` 参与排序，MILP4 另固定对角元为0 | MILP1 及其强化版用 `W`，MILP2 用 `Order_pp`，MILP3 用 `W`，MILP4 用 `Z`。MILP4 不再固定对角元 |
| 式（13）～（20）候选位置 `L_{f,k}`，`q_{f,k}=∣Ω_k∣` | `Locations = 1..n_jobs`（各算例中每个工件在每台机器上加工一次，故 `∣Ω_k∣=n`） | 同左 |
| 式（21）～（27）时间范围 `H=L` | `Time = 0..T_max`，`T_max = L` | `H` 由输入给出：默认 `ΣT`，`--tight-h` 取 `min(ΣT, U − min T_p)`；`--window` 加入工序开工时间窗和 `Cmax ≤ U` |
| 式（24）占用变量的滑动求和 | 直接求和 | 等价的递推写法 `Occ[t] = Occ[t−1] + XT[t] − XT[t−p]` |
| 式（26）`CJ_i` | MILP3 的 `Ci[i]` 等于末工序完工时刻 | MILP3 的 `C[i]` 不小于末工序完工时刻，取回等号不影响最优值 |
| 式（28）～（31）紧邻关系 | `Xop[i][j][f] = X[i][f]`，代码另设虚拟节点入度上限，由流平衡及出度上限可推出 | 同左 |
| 式（32）相邻工序的时间衔接 | 同论文；另有虚拟起点弧的冗余约束 | 同左 |
| 式（44）`Cmax ≥ LB0` | `MILP1_LB.mod` 中的 `lower_bound` | `MILP1.mod` 中的 `target`，取 0 时不加入 |
| 式（45）～（50）CP | `alternative`、`presenceOf`、`endBeforeStart`、`noOverlap` | 同左 |

时间窗 / Start-time window　记加工总工时为 D，工件在工序 (i,j) 之前和之后的加工工时和分别为 r、q。复测同时使用 --big-m U --tight-h --window。H=min(D,U−min_p T_p)，ES=r，LS=min(H,U−T_p−q)−T_ij。开工使用 ES..LS，占用使用 ES..LS+T_ij−1，整体占用时段为 0..H−1。

### 五种子复测 / Five-seed tests

`experiments/runs.csv` 的 `seeds` 取根目录 `models/MILP1.mod` 和 `models/MILP1_LB.mod`，14 线程，种子 1～5，`epgap=epagap=0`，`clocktype=2`，`mipdisplay=4`。以各算例清单的时限为准。`revision/run_revision.py --seeds` 选择种子但不切换到旧模型。汇总文件给出总时间和总节点数，DA09 分阶段数据见 `experiments/da09_stages.csv`（投稿附件附表6）。

The archived five-seed runs used the original MILP1 and MILP1_LB files with 14 threads and zero relative and absolute MIP gap tolerances. The --seeds option selects random seeds, not a model version. The stage breakdown is given in `experiments/da09_stages.csv` (supplementary table 6).
