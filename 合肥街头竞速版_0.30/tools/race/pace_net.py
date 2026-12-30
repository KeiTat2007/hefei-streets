"""Run the existing local UDP regression against the r9a release."""
from pathlib import Path
import os,sys,contextlib
import net_test as n
root=Path(__file__).resolve().parents[2]
out=root/'reports'/'车手r9a'/'net'
out.mkdir(exist_ok=True,parents=True)
n.G=str(root/'builds'/'竞速车手_r9a')
n.R=str(out)
os.environ["EXE"]="HeFeiRace.exe"
n.CASES['ultra']=dict(n=2,ai=2,net=(25,4,.01),track='ring',rounds=1,
    args={0:["--level=4","--drivercheck","--after=10"],1:["--via=list","--drivercheck","--after=10"]})
n.CASES['typed']=dict(n=2,ai=2,net=(10,2,.0),track='lakes',rounds=1,
    args={0:["--level=4","--drivercheck"],1:["--via=type","--drivercheck"]})
n.CASES['relay']=dict(n.CASES['ultra'],args={0:["--level=4","--drivercheck","--after=10"],1:["--via=type","--drivercheck","--after=10"]})
def run(name, port):
    dest=out/(name+'.txt')
    c=n.CASES[name]
    with dest.open('w',encoding='utf8') as stream, contextlib.redirect_stdout(stream):
        print(c,flush=True)
        result=n.run(name,c,port)
    if name in ('ultra','typed','relay'):
        grids=[[s for s in (out/'reports/net'/f'{name}_{i}.log').read_text(encoding='utf8').splitlines() if '[net] GRID ' in s] for i in range(2)]
        result=result and grids[0]==grids[1] and bool(grids[0])
        with dest.open('a',encoding='utf8') as stream: print('各端阵容',grids,file=stream)
    print(name,result,flush=True)
    return result
if __name__=='__main__':
    p=int(sys.argv[1])
    sys.exit(0 if all([run(name,p+i) for i,name in enumerate(sys.argv[2:])]) else 1)
