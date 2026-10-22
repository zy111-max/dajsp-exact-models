/******************************************************************************

 *MILP1

 ******************************************************************************/

//-----------------------------------------------------------------------------
// 数据声明
//-----------------------------------------------------------------------------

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
int machine_route[Jobs][Ops] = ...;
int job_to_product[Jobs] = ...;
int assembly_time[Products] = ...;

//-----------------------------------------------------------------------------
// 预处理 / 派生数据
//-----------------------------------------------------------------------------

// 一个足够大的正数 (大M)
// 这个值应当大于可能的最大完工时间
int M = sum(i in Jobs, j in Ops) processing_time[i][j] + sum(p in Products) assembly_time[p];

// 为每个产品，列出它所需要的所有工件
{int} jobs_for_product[p in Products] = {i | i in Jobs : job_to_product[i] == p};

//-----------------------------------------------------------------------------
// 决策变量
//-----------------------------------------------------------------------------

// B[i][j]: 工件i的工序j的开始时间
dvar float+ B[Jobs][Ops];
// C[i]: 工件i的完工时间
dvar float+ C[Jobs];
// A[p]: 产品p的装配开始时间
dvar float+ A[Products];
// Cp[p]: 产品p的完工时间
dvar float+ Cp[Products];
// Cmax: 最大完工时间 (Makespan)
dvar float+ Cmax;

// X[i][f]: 布尔变量，如果工件i被分配到工厂f，则为1，否则为0
dvar boolean X[Jobs][Factories];

// Y_seq[i1][j1][i2][j2]: 布尔变量，如果工序(i1, j1)在工序(i2, j2)之前加工，则为1
// 这个变量为所有工序对定义，但其意义仅在存在资源冲突时由约束强制执行
dvar boolean Y_seq[Jobs][Ops][Jobs][Ops];

// W[p1][p2]: 布尔变量，如果产品p1在产品p2之前装配，则为1
dvar boolean W[Products][Products];


//-----------------------------------------------------------------------------
// 目标函数
//-----------------------------------------------------------------------------

minimize Cmax;

//-----------------------------------------------------------------------------
// 约束条件
//-----------------------------------------------------------------------------

subject to {
  
  // --- 第1部分: 工厂分配 ---

  // 约束C1: 每个工件必须且只能被分配到一个工厂
  forall(i in Jobs)
    sum(f in Factories) X[i][f] == 1;

  // --- 第2部分: 加工阶段 ---

  // 约束C2: 工件内工序的先后顺序 (工艺路线约束)
  forall(i in Jobs, j in 1..n_ops_per_job-1)
    B[i][j+1] >= B[i][j] + processing_time[i][j];

  // 约束C3: 机器不重叠约束 (使用大M方法)
  // 遍历所有不同的工序对
  forall(i1, i2 in Jobs: i1 < i2, j1, j2 in Ops)
    // 遍历所有工厂
    forall(f in Factories)
      // 这个约束仅当两个工序在该工厂使用同一台机器时才相关
      if (machine_route[i1][j1] == machine_route[i2][j2]) {
        // 这组约束仅当两个工件都被分配到该工厂f时才生效
        B[i2][j2] >= B[i1][j1] + processing_time[i1][j1] 
          - M * (2 - X[i1][f] - X[i2][f] + Y_seq[i1][j1][i2][j2]);
          
        B[i1][j1] >= B[i2][j2] + processing_time[i2][j2] 
          - M * (3 - X[i1][f] - X[i2][f] - Y_seq[i1][j1][i2][j2]);
      }
  
  // 约束C4: 工件完工时间的定义
  forall(i in Jobs)
    C[i] >= B[i][n_ops_per_job] + processing_time[i][n_ops_per_job];
    
  // --- 第3部分: 装配阶段 ---

  // 约束C5: 装配准备就绪约束 (齐套性)
  // 一个产品只有在它所需的所有工件都完工后才能开始装配
  forall(p in Products, i in jobs_for_product[p])
    A[p] >= C[i];
    
  // 约束C6: 装配线不重叠约束
  forall(p1, p2 in Products: p1 < p2) {
    A[p2] >= A[p1] + assembly_time[p1] - M * (1 - W[p1][p2]);
    A[p1] >= A[p2] + assembly_time[p2] - M * W[p1][p2];
  }

  // 约束C7: 产品完工时间的定义
  forall(p in Products)
    Cp[p] == A[p] + assembly_time[p];
    
  // --- 第4部分: 全局目标 ---

  // 约束C8: 最大完工时间的定义
  // 最大完工时间是最后一个完工产品的完工时间
  forall(p in Products)
    Cmax >= Cp[p];
}