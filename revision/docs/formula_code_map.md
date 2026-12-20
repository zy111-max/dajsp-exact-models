# 论文公式与 OPL 代码对照 / Formula–code map

公式编号对应修改稿。`models/` 为 v1.0.0 模型，保持不变；`revision/models/` 为补充实验所用模型。两者描述同一组模型，差异如下。
Equation numbers refer to the revised manuscript. `models/` holds the unchanged v1.0.0 files, `revision/models/` the files of the additional experiments.

| 论文 | `models/`（v1.0.0） | `revision/models/` |
|---|---|---|
| 大 M：`L` 为全部加工时间与装配时间之和，`U` 为可行上界 | 模型内计算，取 `L`；MILP3 的装配约束取 `L+1` | 由输入给出，`--big-m L` 或 `--big-m U` |
| 式（4）（5）`Y`，`i<i'` 且两道工序在同类机器上加工 | `Y_seq = 1 − Y`：`Y_seq=0` 表示 `(i1,j1)` 先于 `(i2,j2)`（源文件注释的方向与约束相反，以本表为准） | `Y` 与论文一致，`Y=1` 表示前者先加工 |
| 式（6）`CJ_i` | `C[i]`，只对末道工序建立 | 同左 |
| 式（8）（9）`Z`，`p<p'` | `W`（MILP1）、`Z_assembly`（MILP3）、`Z`（MILP2、MILP4），均只用 `p1<p2`；MILP4 另将对角元固定为 0 | 同左，不再固定对角元 |
| 式（13）～（20）候选位置 `L_{f,k}`，`q_{f,k}=|Ω_k|` | `Locations = 1..n_jobs`（各算例中每个工件在每台机器上加工一次，故 `|Ω_k|=n`） | 同左 |
| 式（21）～（27）时间范围 `H=L` | `Time = 0..T_max`，`T_max = L` | `H` 由输入给出：默认 `ΣT`，`--tight-h` 取 `min(ΣT, U − min T_p)`；`--window` 加入工序开工时间窗和 `Cmax ≤ U` |
| 式（24）占用变量的滑动求和 | 直接求和 | 等价的递推写法 `Occ[t] = Occ[t−1] + XT[t] − XT[t−p]` |
| 式（26）`CJ_i` | 等式 | `C[i] ≥` 末道工序完工时刻，最优值相同 |
| 式（28）～（31）紧邻关系 | 辅助变量 `Xop[i][j][f] = X[i][f]`；另有两行冗余约束 | 同左 |
| 式（32）相邻工序的时间衔接 | 同论文；另有虚拟起点弧的冗余约束 | 同左 |
| 式（44）`Cmax ≥ LB0` | `MILP1_LB.mod` 中的 `lower_bound` | `MILP1.mod` 中的 `target`，取 0 时不加入 |
| 式（45）～（50）CP | `alternative`、`presenceOf`、`endBeforeStart`、`noOverlap` | 同左 |

时间窗 / start-time window：最早开工时刻为同一工件前序工序加工时间之和；最晚开工时刻为 `U` 减去本工序及其后续工序的加工时间和所属产品的装配时间。
