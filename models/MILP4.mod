
/*************** 数据 ***************/
int n_jobs = ...;
int n_machines = ...;
int n_ops_per_job = ...;
int n_factories = ...;
int n_products = ...;

range Jobs      = 1..n_jobs;
range Machines  = 1..n_machines;
range Ops       = 1..n_ops_per_job;
range Factories = 1..n_factories;
range Products  = 1..n_products;

int processing_time[Jobs][Ops] = ...;
int machine_route[Jobs][Ops] = ...;
int job_to_product[Jobs] = ...;
int assembly_time[Products] = ...;


int BigM = 
    sum(i in Jobs, j in Ops) processing_time[i][j]
  + sum(p in Products) assembly_time[p];

/*************** 派生集合 ***************/

/* 每个产品对应的工件集合 */
{int} JobsOfProduct[p in Products] = 
   { i | i in Jobs : job_to_product[i] == p };

/* 实际工序结点 */
tuple Node {
  key int i;   // 工件索引；虚拟结点时 i = 0
  key int j;   // 工序索引；虚拟结点时 j = k
  int k;       // 对应机器类型
  int pt;      // 加工时间；虚拟结点时 pt = 0
}

/* 相邻关系弧：从前驱结点 (pi,pj) 指向紧后结点 (si,sj) */
tuple Arc {
  key int pi;  // 前驱工件索引；虚拟结点时 pi = 0
  key int pj;  // 前驱工序索引；虚拟结点时 pj = k
  key int si;  // 紧后工件索引；虚拟结点时 si = 0
  key int sj;  // 紧后工序索引；虚拟结点时 sj = k
  int k;       // 所属机器类型
  int ppt;     // 前驱结点加工时间
}

/* 实际工序集合 */
{Node} RealNodes = 
  { <i, j, machine_route[i][j], processing_time[i][j]>
    | i in Jobs, j in Ops };

/* 虚拟结点集合：每类机器一个虚拟起止结点 O_{0,k} */
{Node} VirtualNodes = 
  { <0, k, k, 0> | k in Machines };

/* 全部结点 */
{Node} AllNodes = RealNodes union VirtualNodes;

/* 全部可行相邻弧：
   1) 前驱与紧后必须属于同一机器类型；
   2) 不允许结点自身指向自身；
   3) 不允许虚拟结点指向虚拟结点 */
{Arc} Arcs = 
  { <u.i, u.j, v.i, v.j, u.k, u.pt>
    | u in AllNodes, v in AllNodes
    : u.k == v.k
      && !(u.i == v.i && u.j == v.j)
      && !(u.i == 0 && v.i == 0) };

/*************** 决策变量 ***************/

/* 工件-工厂分配变量 X_{i,f} */
dvar boolean X[Jobs][Factories];

/* 工序-工厂分配变量 X_{i,j,f} */
dvar boolean Xop[Jobs][Ops][Factories];

/* 相邻关系变量 W_{i,j,i',j',f}
   若在工厂 f 中，工序 (si,sj) 紧后于工序 (pi,pj) 加工，则 W[a][f] = 1 */
dvar boolean W[Arcs][Factories];

/* 工序开始时间 S_{i,j} */
dvar float+ S[Jobs][Ops];

/* 工件完工时间 C_i */
dvar float+ Cjob[Jobs];

/* 产品装配开始时间 A_p */
dvar float+ A[Products];

/* 产品完工时间 C_p */
dvar float+ Cprod[Products];

/* 装配阶段先后关系变量 Z_{p,p'} */
dvar boolean Z[Products][Products];

/* 最大完工时间 Cmax */
dvar float+ Cmax;

/*************** 目标函数 ***************/
minimize Cmax;

/*************** 约束 ***************/
subject to {

  /***** (45) 工件分配约束：每个工件只能分配到一个工厂 *****/
  forall(i in Jobs)
    sum(f in Factories) X[i][f] == 1;

  /***** (46) 工序分配一致性约束：同一工件所有工序在同一工厂加工 *****/
  forall(i in Jobs, j in Ops, f in Factories)
    Xop[i][j][f] == X[i][f];

  /***** (47) 每个实际工序在所选工厂中恰有一个紧前工序（含虚拟结点） *****/
  forall(i in Jobs, j in Ops, f in Factories)
    sum(a in Arcs : a.si == i && a.sj == j) W[a][f] == Xop[i][j][f];

  /***** (48) 每个实际工序在所选工厂中恰有一个紧后工序（含虚拟结点） *****/
  forall(i in Jobs, j in Ops, f in Factories)
    sum(a in Arcs : a.pi == i && a.pj == j) W[a][f] == Xop[i][j][f];

  /***** (49a) 每个工厂每台机器至多有一条从虚拟结点出发的弧 *****/
  forall(k in Machines, f in Factories)
    sum(a in Arcs : a.pi == 0 && a.pj == k) W[a][f] <= 1;

  /***** (49b) 每个工厂每台机器至多有一条指向虚拟结点的弧 *****/
  forall(k in Machines, f in Factories)
    sum(a in Arcs : a.si == 0 && a.sj == k) W[a][f] <= 1;

  /***** (49c) 虚拟结点首尾平衡约束 *****/
  forall(k in Machines, f in Factories)
    sum(a in Arcs : a.pi == 0 && a.pj == k) W[a][f]
    ==
    sum(a in Arcs : a.si == 0 && a.sj == k) W[a][f];

  /***** (50a) 相邻工序时间衔接约束：前驱为实际工序 *****/
  forall(a in Arcs, f in Factories : a.pi > 0 && a.si > 0)
    S[a.si][a.sj] >= S[a.pi][a.pj] + a.ppt - BigM * (1 - W[a][f]);

  /***** (50b) 当前驱为虚拟结点时，后继工序开始时间非负（可省略，但保留更清晰） *****/
  forall(a in Arcs, f in Factories : a.pi == 0 && a.si > 0)
    S[a.si][a.sj] >= - BigM * (1 - W[a][f]);

  /***** (51) 工件内部工艺顺序约束 *****/
  forall(i in Jobs, j in 1..n_ops_per_job-1)
    S[i][j+1] >= S[i][j] + processing_time[i][j];

  /***** (53) 工件完工时间约束 *****/
  forall(i in Jobs, j in Ops)
    Cjob[i] >= S[i][j] + processing_time[i][j];

  /***** (54) 装配齐套性约束 *****/
  forall(p in Products, i in JobsOfProduct[p])
    A[p] >= Cjob[i];

  /***** Z 对角线固定为0（非必须，但有助于规整） *****/
  forall(p in Products)
    Z[p][p] == 0;

  /***** (55)-(56) 单装配机非重叠约束：只对 p < pp 建立 *****/
  forall(p in Products, pp in Products : p < pp) {
    A[p]  + assembly_time[p]  <= A[pp] + BigM * (1 - Z[p][pp]);
    A[pp] + assembly_time[pp] <= A[p]  + BigM * Z[p][pp];
  }

  /***** (57) 产品完工时间定义 *****/
  forall(p in Products)
    Cprod[p] == A[p] + assembly_time[p];

  /***** (58) 最大完工时间约束 *****/
  forall(p in Products)
    Cmax >= Cprod[p];
}

