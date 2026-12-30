"""Headless 60Hz driving regression. Run from the racing project root."""
from pathlib import Path
import argparse,subprocess,uuid,time,os,sys,concurrent.futures as cf,re,json
root=Path(__file__).resolve().parents[2]
tracks='ring lakes north alley wring wsouth wtour tour landmark cross grand sprint outer jinzhai wouter dash'.split()
def main():
    p=argparse.ArgumentParser()
    p.add_argument('group')
    p.add_argument('src')
    p.add_argument('spec',nargs='+',help='track:level:kind:seed:opponents:traffic:options')
    p.add_argument('-j',type=int,default=4)
    args=p.parse_args()
    exe=(root/args.src).resolve()
    assert exe.is_file()
    d=root/'reports'/'车手r9a'/args.group
    d.mkdir(parents=True,exist_ok=False)
    (d/'args.txt').write_text(subprocess.list2cmdline(sys.argv),encoding='utf8')
    def run(pair):
        z,(tr,lv,kind,seed,n,tf,more)=pair
        name=f'{z:03}_{tr}_{lv}_{kind}_{seed}'
        cmd=[str(exe),'--headless','--audio-driver','Dummy','--fixed-fps','60','--','--profile=qa9a_'+uuid.uuid4().hex[:12],'--local','--racetest=ai','--track='+tr,'--seed='+seed,'--level='+lv,'--n='+n,'--traffic='+tf,'--people='+('0' if tf=='0' else '1'),'--auto','--laps=1']
        if kind!='mix':cmd.append('--kind='+kind)
        cmd+=['--'+s for s in more.split('+') if s]
        path=d/(name+'.log')
        with path.open('wb') as f:
            t=time.time()
            try:code=subprocess.run(cmd,cwd=exe.parent,stdout=f,stderr=subprocess.STDOUT,timeout=660,creationflags=subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS).returncode
            except subprocess.TimeoutExpired:code=-1
        s=path.read_text(encoding='utf-8',errors='replace')
        rows=[m.split('|') for m in re.findall(r'\[ai\] 结果 (.+)',s)]
        errors=[x for x in s.splitlines() if 'FAIL' in x or 'SCRIPT ERROR' in x or 'Parse Error' in x or ('ERROR:' in x and 'still in use at exit' not in x)]
        ok=code==0 and bool(re.search('DONE 通过 [1-9][0-9]* 失败 0',s)) and not errors and len(rows)==int(n)+1 and all(r[4]=='完成' for r in rows)
        log=dict(file=name,track=tr,level=int(lv),car=kind,seed=int(seed),n=int(n),traffic=int(tf),options=more,elapsed=round(time.time()-t,1),code=code,ok=ok,rows=rows,errors=errors[:4])
        print(name,ok,log['elapsed'],[r[5] for r in rows],errors[:1],flush=True)
        with (d/'runs.jsonl').open('a',encoding='utf8') as out: out.write(json.dumps(log,ensure_ascii=False)+'\n')
        return ok
    cases=[]
    for spec in args.spec:
        tr,lv,k,sd,n,t,m=(spec+'::::::').split(':')[:7]
        for tr1 in (tracks if tr=='all' else tr.split(',')):
            for s in (sd or '31').split(','):
                for l in (lv or '4').split(','):
                    for kind in (k or 'swift').split(','):
                        cases.append((tr1,l,kind,s,n or '0',t or '0',m))
    with cf.ThreadPoolExecutor(max_workers=args.j) as pool:
        ok=list(pool.map(run,enumerate(cases)))
    print(sum(ok),len(ok))
    return int(not all(ok))
if __name__=='__main__':sys.exit(main())
