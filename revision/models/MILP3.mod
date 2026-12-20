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
int H = ...;
int M = ...;
int U = ...;          // verified feasible makespan (only used when useWin == 1)
int useWin = ...;     // 1: start of O(i,j) restricted to [ES, LS] (every schedule with Cmax <= U obeys it)
range Time = 0..H-1;
int ES[i in Jobs][j in Ops] = useWin==1 ? sum(h in Ops:h<j) processing_time[i][h] : 0;
int LS[i in Jobs][j in Ops] = useWin==1
    ? minl(H-processing_time[i][j],
           U-assembly_time[job_to_product[i]]-sum(h in Ops:h>j) processing_time[i][h]-processing_time[i][j])
    : H-processing_time[i][j];
assert forall(i in Jobs, j in Ops) LS[i][j] >= ES[i][j];
// Only t <= H-p occurs in the extracted model. The unused array slots have no columns.
dvar boolean XT[Jobs][Ops][Factories][Time];
dvar boolean Occ[Jobs][Ops][Factories][Time];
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


dvar boolean W[Products][Products];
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



  // With useWin == 0: ES = 0, LS = H - p, and the window is the whole range.
  forall(i in Jobs,j in Ops,f in Factories)
    sum(t in ES[i][j]..LS[i][j]) XT[i][j][f][t] == X[i][f];
  forall(i in Jobs,j in Ops)
    B[i][j] == sum(f in Factories,t in ES[i][j]..LS[i][j]) t*XT[i][j][f][t];
  // Rolling occupancy: add a start at t, subtract the start at t-p (only inside the window).
  forall(i in Jobs,j in Ops,f in Factories,t in ES[i][j]..LS[i][j]+processing_time[i][j]-1)
    Occ[i][j][f][t] == (t>ES[i][j] ? Occ[i][j][f][t-1] : 0)
      + (t<=LS[i][j] ? XT[i][j][f][t] : 0)
      - (t-processing_time[i][j]>=ES[i][j] ? XT[i][j][f][t-processing_time[i][j]] : 0);
  forall(k in Machines,f in Factories,t in Time)
    sum(i in Jobs,j in Ops: machine_route[i][j]==k && t>=ES[i][j]
                            && t<=LS[i][j]+processing_time[i][j]-1) Occ[i][j][f][t]<=1;
  forall(h in 1..1:useWin==1) Cmax <= U;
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
