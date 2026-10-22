/**************************************************************
 * OPL 12.8.0 Model
 * 作者：Gemini
 * 模型：分布式装配作业车间调度问题 (DAJSP) - 基于位置的非柔性建模 (已修正)
 **************************************************************/

// =========== 1. 参数声明 ===========
// --- 基本计数
int n_jobs = ...;
int n_machines = ...;
int n_ops_per_job = ...;
int n_factories = ...;
int n_products = ...;

// --- 迭代范围
range Jobs = 1..n_jobs;
range Machines = 1..n_machines;
range Operations = 1..n_ops_per_job;
range Factories = 1..n_factories;
range Products = 1..n_products;
// 为机器上的加工位置定义一个安全的上界范围
// 在最坏情况下，一台机器可能需要加工所有工件的某些工序，因此 n_jobs 是一个安全的上界
range Locations = 1..n_jobs; 

// --- 输入数据数组
// processing_time[i-1][j-1] 是工件i工序j的加工时间
int processing_time[0..n_jobs-1][0..n_ops_per_job-1] = ...; 
// machine_route[i-1][j-1] 是工件i工序j被指定的机器
int machine_route[0..n_jobs-1][0..n_ops_per_job-1] = ...;
// job_to_product[i-1] 是工件i所属的产品
int job_to_product[0..n_jobs-1] = ...;
// assembly_time[p-1] 是产品p的装配时间
int assembly_time[0..n_products-1] = ...;


// =========== 2. 辅助数据结构 ===========
// 创建一个集合，用于存储每个产品包含的工件
//【已修正】集合推导中的条件分隔符应为冒号 ":" 而不是逗号 ","
{int} JobsInProduct[p in Products] = {i | i in Jobs : job_to_product[i-1] == p};

// M 是一个足够大的正数，用于线性化约束
// 一个安全的上界是所有加工时间和装配时间的总和
int M;
execute {
    var total_proc_time = 0;
    for(var i in Jobs) {
      for(var j in Operations) {
        total_proc_time += processing_time[i-1][j-1];
      }
    }
    var total_asm_time = 0;
    for(var p in Products) {
      total_asm_time += assembly_time[p-1];
    }
    M = total_proc_time + total_asm_time;
}


// =========== 3. 决策变量声明 ===========
// 如果工件 i 分配到工厂 f，则 Z_if[i][f] 为 1
dvar boolean Z_if[Jobs][Factories];

// 如果工件 i 的工序 j 在工厂 f 的其指定机器的第 l 个位置加工，则 X_ijfl[i][j][f][l] 为 1
dvar boolean X_ijfl[Jobs][Operations][Factories][Locations];

// 如果产品 p1 在产品 p2 之前装配，则 Order_pp[p1][p2] 为 1
dvar boolean Order_pp[Products][Products];

// 工件 i 的工序 j 的开始加工时间
dvar float+ B_ij[Jobs][Operations];

// 工厂 f 中机器 k 上第 l 个位置的可用开始时间
dvar float+ S_fkl[Factories][Machines][Locations];

// 工件 i 在加工阶段的完工时间
dvar float+ C_i[Jobs];

// 产品 p 的开始装配时间
dvar float+ A_p[Products];

// 产品 p 的最终完工时间
dvar float+ C_p[Products];

// 整个调度的最大完工时间
dvar float+ Cmax;


// =========== 4. 目标函数 ===========
// 最小化最大完工时间
minimize Cmax;


// =========== 5. 约束条件 ===========
subject to {

  // --- 加工阶段约束 ---

  // 约束1：每个工件必须且只能分配到一个工厂
  forall(i in Jobs)
    sum(f in Factories) 
      Z_if[i][f] == 1;

  // 约束2：每个工件的每道工序，必须被分配到所有工厂中其指定机器的某一个位置上
  forall(i in Jobs, j in Operations)
    sum(f in Factories, l in Locations)
      X_ijfl[i][j][f][l] == 1;

  // 约束3：确保一个工件的所有工序都在其被分配的同一个工厂内加工
  forall(i in Jobs, j in Operations, f in Factories)
    sum(l in Locations)
      X_ijfl[i][j][f][l] == Z_if[i][f];

  // 约束4：在每个工厂的每台机器上，每一个位置最多只能安排一道工序
  forall(f in Factories, k in Machines, l in Locations)
    sum(i in Jobs, j in Operations : machine_route[i-1][j-1] == k)
      X_ijfl[i][j][f][l] <= 1;

  // 约束5：工件内部的工序先后顺序约束
  forall(i in Jobs, j in 1..n_ops_per_job-1)
    B_ij[i][j+1] >= B_ij[i][j] + processing_time[i-1][j-1];

  // 约束6：同一台机器上，后一位置的开始时间必须不早于前一位置上工序的完成时间
  forall(f in Factories, k in Machines, l in 1..card(Locations)-1)
    S_fkl[f][k][l+1] >= S_fkl[f][k][l] + sum(i in Jobs, j in Operations : machine_route[i-1][j-1] == k)
      (X_ijfl[i][j][f][l] * processing_time[i-1][j-1]);

  // 约束7：将一道工序的开始时间与其被分配到的机器位置的开始时间对齐 (Big-M)
  forall(i in Jobs, j in Operations, f in Factories, l in Locations) {
    B_ij[i][j] >= S_fkl[f][machine_route[i-1][j-1]][l] - M * (1 - X_ijfl[i][j][f][l]);
    B_ij[i][j] <= S_fkl[f][machine_route[i-1][j-1]][l] + M * (1 - X_ijfl[i][j][f][l]);
  }

  // 约束8：工件在加工阶段的完工时间
  forall(i in Jobs)
    C_i[i] >= B_ij[i][n_ops_per_job] + processing_time[i-1][n_ops_per_job-1];


  // --- 装配阶段约束 ---

  // 约束9：装配齐套性约束，产品装配需等待其所有工件完工
  forall(p in Products, i in JobsInProduct[p])
    A_p[p] >= C_i[i];

  // 约束10：装配线占用约束，任意两个产品不能同时装配 (Big-M)
  forall(p1 in Products, p2 in Products : p1 < p2) {
    A_p[p2] >= A_p[p1] + assembly_time[p1-1] - M * (1 - Order_pp[p1][p2]);
    A_p[p1] >= A_p[p2] + assembly_time[p2-1] - M * Order_pp[p1][p2];
  }

  // 约束11：产品最终完工时间
  forall(p in Products)
    C_p[p] == A_p[p] + assembly_time[p-1];

  // 约束12：最大完工时间定义
  forall(p in Products)
    Cmax >= C_p[p];
    
      // 约束13：强制机器上的已用位置必须是连续的，从位置1开始
  // 如果位置 l 未被使用，则位置 l+1 也不能被使用
  forall(f in Factories, k in Machines, l in 1..card(Locations)-1)
    sum(i in Jobs, j in Operations : machine_route[i-1][j-1] == k) 
      X_ijfl[i][j][f][l] >= 
    sum(i in Jobs, j in Operations : machine_route[i-1][j-1] == k) 
      X_ijfl[i][j][f][l+1];
    
}
 


