"""Optional inside path at the southbound junction, retaining the route gate indices."""
from pace_line import *
from scipy.interpolate import CubicSpline
base=json.loads((out/'pace_tour.json').read_text(encoding="utf8"))
p=np.array(base["p"])[:,:2]
def variant(via,key):
    a,b=742,821
    x=np.vstack((p[a-2:a+1],via,p[b:b+3]))
    d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(x,axis=0),axis=1))]
    q=p.copy()
    q[a:b+1]=CubicSpline(d,x)(np.linspace(d[2],d[-3],b-a+1))
    n=normals(q,False)[1]
    ss=layout(remap(q))
    pts=CubicSpline(np.arange(len(q)),q)(np.arange(a,b,.2))
    cl=at(CL['g'],*pts.T)
    print(key,round(float(cl.min()),2),len(cl[cl<1.85]), np.unique(np.rint(pts[cl<1.85]).astype(int),axis=0)[:9].tolist(), round(float(max(abs(curv(q,False)[a:b]))),3))
    wl,wr=widths(q,n,ss,[1,2,3,4],10,.9)
    fl,fr=[nd.minimum_filter1d(w,3) for w in widths(q,n,ss,[1,2,3,4],14,1.1)]
    wp=yof(q,ss)
    guide=dict(p=np.c_[q,wp].round(3).tolist(),w=np.c_[wl,wr,fl,fr].tolist(),k=curv(q,False).round(6).tolist(),g=gate_indices(q))
    for k in ['p','w','k']:
        guide[k][:a-2]=base[k][:a-2];guide[k][b+3:]=base[k][b+3:]
    print("crossings",guide["g"],"was",base["g"])
    (out/('attack_'+key+'.json')).write_text(json.dumps(guide,separators=(',',':')),encoding='utf8')


variant([(266,101),(258,111),(252,116.6),(244,120),(231,137),(218,166),(208,191),(197,214),(182,223),(160,223),(140,222)],"field")
