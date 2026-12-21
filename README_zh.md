# DAJSP精确模型与离线实验代码

本仓库公开四种MILP模型、下界强化模型和CP模型，以及统一的实验运行程序。**代码版本v1.0.0，算例版本v1.1.0。** 六个模型、运行程序及输入文件与已完成的 `20261021_091450` 实验对应；发布时只调整启动脚本的Python路径，并补充说明和校验工具。

**60 个不同算例。DAEP07、DAEP10 已更换，12 项补跑待完成，详见[实验说明](revision/README.md)。** 新增目录 [`revision/`](revision)，包含 34 个扩展算例、补充实验的模型与运行器、972 次求解的参数设置与结果、全部 60 个算例的调度方案、论文公式与代码对照表，以及由公开记录重新计算论文结果表的脚本；v1.0.0 的模型、运行器和 26 个算例保持不变。离线校验：`python revision/verify_revision.py`。

## 目录与模型

| 名称 | 文件 | 建模方式 |
|---|---|---|
| MILP1 | `models/MILP1.mod` | 工序先后关系 |
| MILP2 | `models/MILP2.mod` | 机器位置 |
| MILP3 | `models/MILP3.mod` | 离散时间点 |
| MILP4 | `models/MILP4.mod` | 机器上相邻工序关系 |
| MILP1-LB | `models/MILP1_LB.mod` | MILP1增加最大完工时间下界约束 |
| CP | `models/CP.mod` | 区间变量、可选区间变量和序列变量 |

四种MILP模型的装配阶段均采用产品两两先后关系。CP代码中的 `alternative`、`presenceOf`、`endBeforeStart`、`noOverlap` 和 `endOf` 为CP Optimizer内置功能。代码保留实验时的变量名称，可能与论文中的统一符号不同。模型文件中的历史注释原样保留，不作为当前实验性能结论。

`instances/opl` 为OPL数据，`instances/txt` 为通用文本格式，`instances/bounds` 为下界参数，`instances/manifest.csv` 汇总规模、下界、输入校验值和时间上限。完整来源与修订历史见[算例库v1.1.0](https://github.com/zy111-max/dajsp-benchmark-instances/releases/tag/v1.1.0)。DAM06采用工件2归属产品2的修正版，DA09采用基于Ta09、包含三个产品的版本。

本批26个算例中，每个工件均访问每台机器一次。当前OPL接口采用各工件工序数相同的表示；TXT格式虽支持跳过机器，但若新数据中各工件工序数不等，应先相应调整OPL模型。

## 运行方法

测试环境为64位Windows 11，Python 3.12、IBM ILOG CPLEX Optimization Studio 22.1.0.0。Python 3.10及以上版本即可运行本仓库标准库程序。IBM求解器需要自行安装，本仓库不包含求解器安装文件。

下载并解压仓库，打开该目录下的终端。先在修改配置之前进行离线完整性核验：

```text
python tools/verify_bundle.py
```

然后检查 `config.json` 中的 `oplrun` 路径，必要时修改为本机的 `oplrun.exe` 路径。依次执行：

```text
python run_experiments.py --preflight
python run_experiments.py --smoke
```

微型测试算例独立于论文算例，六种模型均应获得最优目标值7。正式实验可按需运行：

```text
python run_experiments.py --models MILP1 MILP1-LB CP --instances DAM06
python run_experiments.py
```

最后一条命令顺序执行全部26×6=156项任务。Windows下也可使用 `check_only.bat`、`smoke_test.bat` 和 `run_all.bat`；启动脚本通过 `py` 或 `python` 查找Python，不包含作者个人安装路径。准备好Python、求解器及本仓库后，运行过程完全离线。

新结果写入 `results/run_/时间目录`，微型测试写入 `results/smoke_/时间目录`。中断后，可保持原配置和选择参数不变并追加：

```text
python run_experiments.py --resume "results/run_/实际时间目录"
```

复核下界不需要求解器：

```text
python tools/lower_bound.py instances/opl/DAM06.dat
```

计算方法综合工件工艺链、加工机器平均负载及按产品释放时间下界排序的装配尾部负载，与本次实验的下界准备程序一致。校验工具会复核全部26个下界、OPL与TXT一致性及时间上限。

## 实验设置与统计口径

每算例求解上限为“工厂数×产品数×加工工序总数”，范围100—1350秒；同一算例的六类模型使用相同上限。CPLEX线程数为0（自动），CP使用默认自动工作线程。参考实验在Intel Core Ultra 9 285H、标称32 GB内存、64位Windows 11电脑上顺序运行，每个模型与算例组合运行一次。

Windows求解子进程的工作集限制为20 GiB；求解开始前的保护上限为600秒，整个子进程保护上限为600秒＋求解上限＋60秒。这些资源限制与求解器时间上限分别记录。完整实验可能运行数小时，MILP3可能触发内存限制。

`Generate_s` 表示OPL生成时间；`Solve_s` 表示求解调用的墙钟时间，不包含此前的数据读取与OPL生成，但包含求解调用内部的处理；`Process_s` 表示整个求解子进程耗时。`NBV` 为二元变量数，`NV` 为总变量数，`NCV` 为连续变量数，`NC` 为约束数，`NN` 为非零系数数。CP的 `NI`、`NS`、`NC` 采用求解器统计值，约束数可能包含隐式约束。

状态分别标识最优、可行但未证最优、未找到可行解、不可行以及内存/生成时间/进程时间限制和错误。最优状态遵循求解器容差，资源限制不能解释为数学不可行。`summary.csv` 的时间均值只针对已求得最优解的任务；不同成功子集的均值不能直接用于全算例性能排序。下界强化统计采用配对结果，计时会随硬件与求解器配置变化。

## 固定版本与使用说明

论文可引用[代码v1.0.0发布页](https://github.com/zy111-max/dajsp-exact-models/releases/tag/v1.0.0)。`metadata/reference_run.json` 记录与已完成实验核对一致的配置/输入/模型签名，`metadata/checksums.json` 提供逐文件校验值。本仓库未单独指定再利用许可证，不分发IBM软件；算例来源及原始文件保留在独立算例库中。
