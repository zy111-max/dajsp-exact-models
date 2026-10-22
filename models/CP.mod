using CP; 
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


// 决策变量 


// 1. 工序区间变量：
dvar interval ops[i in Jobs][j in Ops] size processing_time[i][j];

// 2. 可选工序区间变量：ij在工厂 f 的调度
// 如果工件 i 不分配给工厂 f，则该变量不存在
dvar interval alt_ops[i in Jobs][j in Ops][f in Factories] optional size processing_time[i][j];

// 3. 装配区间变量
dvar interval assembly[p in Products] size assembly_time[p];

// 4. 序列变量：
// 加工机器序列
dvar sequence machine_seq[f in Factories][m in Machines] 
  in all(i in Jobs, j in Ops : machine_route[i][j] == m) alt_ops[i][j][f];

// 装配机器序列
dvar sequence assembly_seq in all(p in Products) assembly[p];


// 目标函数


// 最小化最大完工时间 (Makespan)
minimize max(p in Products) endOf(assembly[p]);

//-----------------------------------------------------------------------------
// 约束条件
//-----------------------------------------------------------------------------

subject to {
  
  // --- 工厂分配与工序选择 ---
  forall(i in Jobs, j in Ops) {
    // alternative 约束：ops[i][j] 必须且只能等于 alt_ops[i][j][f] 中的某一个
    // 这隐含了工序必须分配给且仅分配给一个工厂
    alternative(ops[i][j], all(f in Factories) alt_ops[i][j][f]);
  }

  // --- 整批工件同厂约束 ---
  // 如果工件的第一道工序在工厂 f，那么该工件的所有其他工序也必须在工厂 f
  // 利用 presenceOf 状态进行逻辑约束
  forall(i in Jobs, f in Factories) {
    forall(j in 1..n_ops_per_job-1) {
       presenceOf(alt_ops[i][j][f]) == presenceOf(alt_ops[i][j+1][f]);
    }
  }

  // --- 工艺路线约束 (Precedence) ---
  forall(i in Jobs, j in 1..n_ops_per_job-1) {
    endBeforeStart(ops[i][j], ops[i][j+1]);
  }

  // --- 机器容量约束 (No Overlap) ---
  forall(f in Factories, m in Machines) {
    noOverlap(machine_seq[f][m]);
  }

  // --- 装配齐套性约束 ---
  // 产品的装配开始时间 >= 组成该产品的所有工件的最后一道工序结束时间
  forall(p in Products) {
    forall(i in Jobs : job_to_product[i] == p) {
      endBeforeStart(ops[i][n_ops_per_job], assembly[p]);
    }
  }

  // --- 装配线容量约束 ---
  noOverlap(assembly_seq);
}

