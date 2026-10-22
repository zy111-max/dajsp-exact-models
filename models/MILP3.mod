/******************************************************************************
 * OPL Model for DAJSP based on Discrete Time Points (Model 3)
 *
 * 警告：此模型仅适用于极小规模算例。
 * 对于题目提供的规模（45工件, 20工序, 大加工时间），此模型会导致变量数量爆炸，
 * CPLEX 将因内存耗尽而无法运行。
 ******************************************************************************/

// --- 1. 参数定义 (从 .dat 文件读取) ---
int n_jobs = ...;
int n_ops_per_job = ...;
int n_machines = ...;
int n_factories = ...;
int n_products = ...;

range Jobs = 1..n_jobs;
range Ops = 1..n_ops_per_job;
range Machines = 1..n_machines;
range Factories = 1..n_factories;
range Products = 1..n_products;

int processing_time[Jobs][Ops] = ...;
int machine_route[Jobs][Ops] = ...; // 内容为机器索引 1..n_machines
int job_to_product[Jobs] = ...;     // 内容为产品索引 1..n_products
int assembly_time[Products] = ...;

// --- 2. 数据预处理与集合定义 ---
// 计算时间视界 T_max (一个极为保守的上界：所有工时之和)
// 在实际 OPL 中，大整数需要注意溢出，但此处作为索引范围边界。
int TotalProcTime = sum(i in Jobs, j in Ops) processing_time[i][j];
int TotalAssyTime = sum(p in Products) assembly_time[p];
int T_max = TotalProcTime + TotalAssyTime; 

range Time = 0..T_max;

// 预处理：属于每个产品的工件集合
{int} jobs_of_product[p in Products] = { i | i in Jobs : job_to_product[i] == p };

// 大M，用于装配阶段的析取约束
float M = T_max + 1; 

// --- 3. 决策变量 ---

// --- 加工阶段 (离散时间) ---
// Zi,f: 工件 i 是否分配给工厂 f
dvar boolean Z[Jobs][Factories];

// Ai,j,f,t: 工件 i 的工序 j 是否在工厂 f 于时间点 t *开始*
// 这是导致模型不可解的核心变量，维度包含 Time
dvar boolean A[Jobs][Ops][Factories][Time];

// Yi,j,f,t: 工件 i 的工序 j 是否在工厂 f 于时间点 t *正在加工*
dvar boolean Y[Jobs][Ops][Factories][Time];

// --- 装配阶段 (连续时间，为了简化模型规模，装配阶段保持连续变量) ---
dvar float+ Ci[Jobs];      // 工件完工时间
dvar float+ Ap[Products];  // 产品装配开始时间
dvar float+ Cp[Products];  // 产品完工时间
// Zp,p': 产品装配顺序 (定义在全集上，约束中只使用 p1 < p2 部分)
dvar boolean Z_assembly[Products][Products]; 

// --- 目标变量 ---
dvar float+ Cmax;

// --- 辅助表达式：计算工序开始时间 ---
// 利用 A 变量计算出的实际开始时间数值
dexpr float start_time_expr[i in Jobs][j in Ops] = 
    sum(f in Factories, t in Time) (t * A[i][j][f][t]);

// --- 4. 目标函数 ---
minimize Cmax;

// --- 5. 约束条件 ---
subject to {
    
    // ====== 加工阶段约束 ======

    // (1) 工厂分配约束：每个工件必须且只能分配到一个工厂
    forall(i in Jobs)
        sum(f in Factories) Z[i][f] == 1;

    // (2) 工序开工约束：每个工序必须且只能在某个工厂的某个时间点开始一次
    forall(i in Jobs, j in Ops)
        sum(f in Factories, t in Time) A[i][j][f][t] == 1;

    // (3) 工厂一致性约束：工序只能在工件所属的工厂开始
    forall(i in Jobs, j in Ops, f in Factories)
        sum(t in Time) A[i][j][f][t] <= Z[i][f];

    // (4) 定义 Y 变量 (加工状态)：建立 A (开始) 和 Y (持续) 的关系
    // 如果工序在 tau 开始，加工时间为 p，则在 [tau, tau + p - 1] 时间段内 Y 为 1。
    // 反之，在时刻 t，如果 tau \in [t - p + 1, t]，则 Y 为 1。
    // 使用 maxl 确保索引为整数
    forall(i in Jobs, j in Ops, f in Factories, t in Time)
        Y[i][j][f][t] == sum(tau in maxl(0, t - processing_time[i][j] + 1) .. t) A[i][j][f][tau];

    // (5) 机器容量约束：同一工厂同一机器在同一时刻只能加工一个工序
    forall(f in Factories, k in Machines, t in Time)
        sum(i in Jobs, j in Ops : machine_route[i][j] == k) Y[i][j][f][t] <= 1;

    // (6) 工艺路线约束 (工件内先后顺序)
    forall(i in Jobs, j in 1..(n_ops_per_job-1))
        start_time_expr[i][j+1] >= start_time_expr[i][j] + processing_time[i][j];

    // (7) 定义工件完工时间 Ci
    forall(i in Jobs)
        Ci[i] == start_time_expr[i][n_ops_per_job] + processing_time[i][n_ops_per_job];

    // ====== 装配阶段约束 ======

    // (8) 齐套性约束：装配开始时间必须晚于所有属工件的完工时间
    forall(p in Products, i in jobs_of_product[p])
        Ap[p] >= Ci[i];

    // (9) 装配机器无重叠约束 (析取约束)
    // 修正了此处的 forall 语法错误
    forall(p1 in Products, p2 in Products : p1 < p2) {
        Ap[p1] + assembly_time[p1] <= Ap[p2] + M * (1 - Z_assembly[p1][p2]);
        Ap[p2] + assembly_time[p2] <= Ap[p1] + M * Z_assembly[p1][p2];
    }

    // (10) 定义产品完工时间
    forall(p in Products)
        Cp[p] == Ap[p] + assembly_time[p];

    // ====== 目标约束 ======
    
    // (11) 定义最大完工时间 Cmax
    forall(p in Products)
        Cmax >= Cp[p];
}