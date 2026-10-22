"""Sequential, resumable DAJSP experiments with separate build/solve timings."""
from __future__ import annotations
import argparse
import csv
import ctypes
import hashlib
import json
import os
import platform
import re
import subprocess
import sys
import time
import atexit
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'tools'))
from instance_io import read_opl, validate

MODELS = ('MILP1', 'MILP2', 'MILP3', 'MILP4', 'MILP1-LB', 'CP')
FIELDS = ['Instance','Model','Repeat','Status','HasSolution','Objective','BestBound','Gap',
          'TimeLimit_s','Generate_s','Solve_s','Process_s','NBV','NV','NCV','NC','NN',
          'NI','NS','EffectiveWorkers','RawStatus','SearchStatus','StopCause',
          'DatasetVersion','InputSHA256','LogFile','Note']


def write_csv(path, rows, fields=None):
    with path.open('w', encoding='utf-8-sig', newline='') as f:
        writer=csv.DictWriter(f,fieldnames=fields or list(rows[0]),lineterminator='\n')
        writer.writeheader();writer.writerows(rows)


def system_metadata():
    result={'platform':platform.platform(),'python':sys.version,'machine':platform.machine()}
    command="[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding; @{CPU=(Get-CimInstance Win32_Processor | Select-Object Name,NumberOfCores,NumberOfLogicalProcessors); OS=(Get-CimInstance Win32_OperatingSystem | Select-Object Caption,Version,OSArchitecture); RAM=(Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory} | ConvertTo-Json -Depth 4"
    try:
        p=subprocess.run(['powershell.exe','-NoProfile','-Command',command],capture_output=True,timeout=25)
        result['hardware']=json.loads(p.stdout.decode('utf-8-sig',errors='replace'))
    except Exception as e:result['hardware_query_note']=str(e)
    return result


def working_set_bytes(process):
    if os.name!='nt':return 0
    class Counters(ctypes.Structure):
        _fields_=[('cb',ctypes.c_ulong),('PageFaultCount',ctypes.c_ulong),
                  *[(name,ctypes.c_size_t) for name in ('PeakWorkingSetSize','WorkingSetSize',
                    'QuotaPeakPagedPoolUsage','QuotaPagedPoolUsage','QuotaPeakNonPagedPoolUsage',
                    'QuotaNonPagedPoolUsage','PagefileUsage','PeakPagefileUsage','PrivateUsage')]]
    counters=Counters();counters.cb=ctypes.sizeof(counters)
    api=ctypes.WinDLL('psapi').GetProcessMemoryInfo
    api.argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_ulong];api.restype=ctypes.c_int
    return counters.WorkingSetSize if api(int(process._handle),ctypes.byref(counters),counters.cb) else 0


def opl_quote(value):return json.dumps(str(value).replace('\\','/'),ensure_ascii=False)


def wrapper(model, instance, data, bound, out, time_limit, config, counts):
    is_cp=model=='CP'
    source=ROOT/'models'/('MILP1_LB.mod' if model=='MILP1-LB' else model+'.mod')
    create='var solver=new IloCP();' if is_cp else 'var solver=new IloCplex();'
    parameters=(f'solver.param.TimeLimit={time_limit}; solver.param.LogVerbosity="Terse";' if is_cp
                else f'solver.tilim={time_limit}; solver.clocktype=2; solver.threads={config["milp_threads"]};')
    if is_cp and config.get('cp_workers') is not None:
        parameters+=f' solver.param.Workers={int(config["cp_workers"])};'
    extra=(f'var lbData=new IloOplDataSource({opl_quote(bound)}); opl.addDataSource(lbData);' if model=='MILP1-LB' else '')
    close_extra='lbData.end();' if model=='MILP1-LB' else ''
    if is_cp:
        status='''var raw=solver.status; var search=solver.info.SearchStatus; var stop=solver.info.SearchStopCause;
          var state=ok ? (search==45 ? "OPTIMAL" : "FEASIBLE") : (search==45 ? "INFEASIBLE" : "NO_FEASIBLE");
          var best=solver.getObjBound();var gap=ok?solver.getObjGap():"";
          var nbv="";var nv="";var ncv="";var nc=solver.info.NumberOfConstraints;var nn="";
          var ni=solver.info.NumberOfIntervalVariables;var ns=solver.info.NumberOfSequenceVariables;
          var workers=solver.info.EffectiveWorkers;'''
        before=''
    else:
        status='''var raw=solver.getCplexStatus();var search="";var stop="";
          var optimal=(raw==1 || raw==101 || raw==102 || raw==129 || raw==130);
          var state=ok ? (optimal ? "OPTIMAL" : "FEASIBLE") : ((raw==3 || raw==103) ? "INFEASIBLE" : "NO_FEASIBLE");
          var best=solver.getBestObjValue();var gap=ok?solver.getMIPRelativeGap():"";
          var nbv=solver.getNbinVars();var nv=solver.getNcols();
          var ncv=nv-nbv-solver.getNintVars();var nc=solver.getNrows();var nn=solver.getNNZs();
          var ni="";var ns="";var workers="";'''
        before=f'''var sizes=new IloOplOutputFile({opl_quote(counts)});
          sizes.writeln("NBV,NV,NCV,NC,NN");
          sizes.writeln(solver.getNbinVars(),",",solver.getNcols(),",",solver.getNcols()-solver.getNbinVars()-solver.getNintVars(),",",solver.getNrows(),",",solver.getNNZs());sizes.close();'''
    return f'''// Generated experiment wrapper. Model generation and solve are timed separately.
main {{
  var src=new IloOplModelSource({opl_quote(source)});
  var def=new IloOplModelDefinition(src);
  {create}
  {parameters}
  var opl=new IloOplModel(def,solver);
  var ds=new IloOplDataSource({opl_quote(data)});opl.addDataSource(ds);{extra}
  writeln("@@GENERATE_BEGIN");var b0=new Date();opl.generate();var b1=new Date();
  {before}
  writeln("@@SOLVE_BEGIN");var s0=new Date();var ok=solver.solve();var s1=new Date();
  {status}
  var out=new IloOplOutputFile({opl_quote(out)});
  out.writeln("Status,HasSolution,Objective,BestBound,Gap,Generate_s,Solve_s,NBV,NV,NCV,NC,NN,NI,NS,EffectiveWorkers,RawStatus,SearchStatus,StopCause");
  out.writeln(state,",",ok,",",ok?solver.getObjValue():"",",",best,",",gap,",",
    (b1.getTime()-b0.getTime())/1000,",",(s1.getTime()-s0.getTime())/1000,",",
    nbv,",",nv,",",ncv,",",nc,",",nn,",",ni,",",ns,",",workers,",",raw,",",search,",",stop);
  out.close();{close_extra}ds.end();opl.end();solver.end();def.end();src.end();
}}
'''


def summarize(folder, records):
    rows=[]
    for model in MODELS:
        subset=[r for r in records if r['Model']==model]
        if not subset:continue
        values=[float(r['Solve_s']) for r in subset if r['Solve_s'] and r['Status']=='OPTIMAL']
        rows.append({'Model':model,'RecordedRuns':len(subset),'OptimalRuns':sum(r['Status']=='OPTIMAL' for r in subset),
                     'FeasibleUnprovenRuns':sum(r['Status']=='FEASIBLE' for r in subset),
                     'MemoryLimitedRuns':sum(r['Status']=='MEMORY_LIMIT' for r in subset),
                     'NoFeasibleRuns':sum(r['Status']=='NO_FEASIBLE' for r in subset),
                     'OtherRuns':sum(r['Status'] not in ('OPTIMAL','FEASIBLE','MEMORY_LIMIT','NO_FEASIBLE') for r in subset),
                     'MeanSolve_s_OptimalRunsOnly':sum(values)/len(values) if values else '',
                     'AllRecordedRunsOptimal':all(r['Status']=='OPTIMAL' for r in subset)})
    if rows:write_csv(folder/'summary.csv',rows)
    pairs=[]
    lookup={(r['Instance'],r['Model'],r['Repeat']):r for r in records}
    for (instance,model,rep),base in lookup.items():
        if model!='MILP1':continue
        lb=lookup.get((instance,'MILP1-LB',rep))
        if not lb or base['Status']!='OPTIMAL' or lb['Status']!='OPTIMAL':continue
        pairs.append({'Instance':instance,'Repeat':rep,'MILP1_s':float(base['Solve_s']),
                      'MILP1_LB_s':float(lb['Solve_s']),'Cmax_equal':abs(float(base['Objective'])-float(lb['Objective']))<1e-5})
    if pairs:
        write_csv(folder/'lower_bound_pairs.csv',pairs)
        a=sum(r['MILP1_s'] for r in pairs)/len(pairs);b=sum(r['MILP1_LB_s'] for r in pairs)/len(pairs)
        report={'matched_optimal_pairs':len(pairs),'MILP1_mean_s':a,'MILP1_LB_mean_s':b,
                'mean_time_reduction_percent':100*(a-b)/a if a else None,
                'all_objectives_equal':all(r['Cmax_equal'] for r in pairs),
                'caution':'Only interpret as full-suite evidence after all intended instance/repeat pairs have finished.'}
        (folder/'lower_bound_summary.json').write_text(json.dumps(report,indent=2),encoding='utf-8')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--models',nargs='+',choices=MODELS,default=list(MODELS))
    parser.add_argument('--instances',nargs='+')
    parser.add_argument('--repeat',type=int,default=1)
    parser.add_argument('--resume',type=Path)
    parser.add_argument('--time-limit-override',type=float)
    parser.add_argument('--preflight',action='store_true')
    parser.add_argument('--smoke',action='store_true',help='All six models on a separate tiny validation case')
    args=parser.parse_args()
    config=json.loads((ROOT/'config.json').read_text(encoding='utf-8'))
    solver=Path(config['oplrun'])
    if not solver.is_file():raise SystemExit(f'oplrun not found: {solver}; edit config.json')
    with (ROOT/'instances/manifest.csv').open(encoding='utf-8-sig',newline='') as f:instances=list(csv.DictReader(f))
    if args.smoke:
        instances=[{'instance':'TINY','data_file':'validation/TINY.dat','bound_file':'validation/TINY_lb.dat','time_limit_s':'10'}]
    if args.instances:
        wanted=set(args.instances);instances=[x for x in instances if x['instance'] in wanted]
        if wanted-set(x['instance'] for x in instances):raise SystemExit('Unknown instance ID')
    for item in instances:
        validate(read_opl(ROOT/item['data_file']),require_nonempty=True)
    if args.repeat<1:raise SystemExit('--repeat must be positive')
    print(f'Preflight passed: {len(instances)} instances, models={args.models}',flush=True)
    if args.preflight:return
    if os.name=='nt':
        import msvcrt
        lock=(ROOT/'.experiment.lock').open('a+b')
        lock.seek(0,2)
        if not lock.tell():lock.write(b'0');lock.flush()
        lock.seek(0)
        try:msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:
            lock.close();raise SystemExit('An experiment from this directory is already running; no second job was started.')
        atexit.register(lock.close)
    folder=args.resume.resolve() if args.resume else ROOT/'results'/('smoke_' if args.smoke else 'run_')/datetime.now().strftime('%Y%m%d_%H%M%S')
    folder.mkdir(parents=True,exist_ok=True)
    for name in ('logs','records','wrappers','counts'):(folder/name).mkdir(exist_ok=True)
    signature=hashlib.sha256(json.dumps({'config':config,'models':args.models,'repeat':args.repeat,
      'time_limit_override':args.time_limit_override},sort_keys=True).encode()
      +b''.join((ROOT/x['data_file']).read_bytes() for x in instances)
      +b''.join(p.read_bytes() for p in sorted((ROOT/'models').glob('*.mod')))).hexdigest()
    if args.resume and (folder/'settings.json').exists():
        old=json.loads((folder/'settings.json').read_text(encoding='utf-8'))
        if old['signature']!=signature:raise SystemExit('Configuration/input mismatch: refusing to mix datasets in a resumed run')
    else:
        meta={**system_metadata(),'config':config,'models':args.models,'instances':[x['instance'] for x in instances],
              'repeat':args.repeat,'signature':signature,'time_limit_override':args.time_limit_override}
        (folder/'settings.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf-8')
    records=[]
    if (folder/'results.csv').exists():
        with (folder/'results.csv').open(encoding='utf-8-sig',newline='') as f:records=list(csv.DictReader(f))
    completed={(r['Instance'],r['Model'],str(r['Repeat'])) for r in records}
    total=len(instances)*len(args.models)*args.repeat
    try:
        for repeat in range(1,args.repeat+1):
            for item in instances:
                for model in args.models:
                    key=(item['instance'],model,str(repeat))
                    if key in completed:continue
                    token=f'{item["instance"]}_{model}_r{repeat}'
                    logfile=folder/'logs'/(token+'.log');record=folder/'records'/(token+'.csv');countfile=folder/'counts'/(token+'.csv')
                    limit=args.time_limit_override or float(item['time_limit_s'])
                    script=folder/'wrappers'/(token+'.mod')
                    script.write_text(wrapper(model,item['instance'],ROOT/item['data_file'],ROOT/item['bound_file'],record,limit,config,countfile),encoding='utf-8')
                    progress={'current':token,'completed':len(records),'planned_runs':total,'time_limit_s':limit,'folder':str(folder)}
                    (folder/'progress.json').write_text(json.dumps(progress,indent=2),encoding='utf-8')
                    print(f'[{len(records)+1}/{total}] {token}, solve limit {limit:g}s',flush=True)
                    start=time.monotonic();killed=None;tail='';offset=0;solve_started=False
                    with logfile.open('wb') as log:
                        process=subprocess.Popen([str(solver),str(script)],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,
                          creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
                        try:
                            while process.poll() is None:
                                time.sleep(.5)
                                try:
                                    with logfile.open('rb') as reader:
                                        reader.seek(offset);part=reader.read();offset=reader.tell()
                                    tail=(tail+part.decode('utf-8',errors='replace'))[-4000:]
                                    solve_started=solve_started or '@@SOLVE_BEGIN' in tail
                                except OSError:pass
                                elapsed=time.monotonic()-start
                                if working_set_bytes(process)>float(config['memory_limit_gib'])*(1024**3):killed='MEMORY_LIMIT'
                                elif not solve_started and elapsed>float(config['generation_limit_s']):killed='GENERATION_TIME_LIMIT'
                                elif elapsed>float(config['generation_limit_s'])+limit+float(config['shutdown_grace_s']):killed='PROCESS_TIME_LIMIT'
                                if killed:process.terminate();process.wait(timeout=15);break
                        except KeyboardInterrupt:
                            process.terminate();process.wait(timeout=15);raise
                    row={field:'' for field in FIELDS}
                    row.update(Instance=item['instance'],Model=model,Repeat=repeat,TimeLimit_s=limit,
                      Process_s=round(time.monotonic()-start,3),DatasetVersion=config['dataset_version'],
                      InputSHA256=hashlib.sha256((ROOT/item['data_file']).read_bytes()).hexdigest(),LogFile=str(logfile.relative_to(folder)))
                    if record.exists():
                        with record.open(encoding='utf-8-sig',newline='') as f:parsed=list(csv.DictReader(f))
                        if parsed:row.update(parsed[-1])
                    if not row['Status']:
                        logtext=logfile.read_text(encoding='utf-8',errors='replace')
                        row['Status']=killed or ('MEMORY_LIMIT' if re.search(r'out of memory|not enough memory|bad_alloc|memory exhausted',logtext,re.I) else 'ERROR')
                        row['Note']='See log; no valid completed solver record. Not an infeasibility proof.'
                        if countfile.exists():
                            with countfile.open(encoding='utf-8-sig',newline='') as f:
                                counts=list(csv.DictReader(f))
                            if counts:row.update(counts[-1])
                    records.append(row);completed.add(key)
                    write_csv(folder/'results.csv',records,FIELDS);summarize(folder,records)
                    print(f'  -> {row["Status"]}, Cmax={row["Objective"]}, solve={row["Solve_s"]}s',flush=True)
    except KeyboardInterrupt:
        print(f'Interrupted. Completed rows are saved. Resume with:\npython run_experiments.py --resume "{folder}"',flush=True)
        return
    (folder/'progress.json').write_text(json.dumps({'completed':len(records),'planned_runs':total,'finished':True},indent=2),encoding='utf-8')
    print(f'Finished. Results: {folder}',flush=True)


if __name__=='__main__':main()
