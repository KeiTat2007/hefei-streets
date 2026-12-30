"""Offline route planning using the project road grid. Never changes gates or collision data."""
from pathlib import Path
import json
import numpy as np
import scipy.ndimage as nd
import scipy.sparse as sp
from scipy.spatial import cKDTree
from route import CL,KD,at,widths,boxqp,resample,normals,ideal,curv,yof
root=Path(__file__).resolve().parents[2]
out=root/'game/data'
t=json.loads((out/'tracks.json').read_text(encoding='utf8'))[0]
ref=np.array(t['p'])[:,:2]
assert t['id']=='tour' and len(t['cps'])==20 and t["start"]==12
N=normals(ref,False)[1]
def layout(a):
    return np.where((a>1240)&(a<1354),'u','g')
def at2(gr,p,s):
    return np.where(layout(s)=='u',at(gr["u"],*p.T),at(gr["g"],*p.T))
def initial():
    # Legal lines through the campus entrances. Pairs are x and z in the current map.
    cuts=[(128,204,[(660,715),(691,714),(722,708),(750,705)]),
          (355,458,[(485,618),(470,622),(462,633),(461,656),(459,664),(454,672),(436,672),(418,671),(404,668),(398,662),(390,662),(376,668),(339,662),(317,659)])]
    path=ref.copy()
    for a,b,via in cuts[::-1]:
        q=resample(np.vstack([ref[a],via,ref[b]]),3,False)
        path=np.vstack((path[:a],nd.gaussian_filter1d(q,1,axis=0,mode="nearest"),path[b+1:]))
    return resample(path,3,False)
def remap(p):
    near=cKDTree(ref).query(p)[1]
    return nd.median_filter(near,5,mode='nearest')
def optimize(path,weight,limit,kinds,cycles=6):
    # Reparameterize by distance after each step so that corner radii can expand.
    p=path.copy()
    for it in range(cycles):
        s=remap(p)
        count=len(p)
        normal=normals(p,False)[1]
        L,R=widths(p,normal,layout(s),kinds,11,limit)
        L,R=[np.maximum(0,nd.minimum_filter1d(w,3)-.48) for w in (L,R)]
        # Move away from any tight inside corners and thin poles.
        offs=np.arange(-4,4.1,.25)
        pts=(p[:,None,:]+normal[:,None,:]*offs[None,:,None]).reshape(-1,2)
        clear=at2(CL,pts,np.repeat(s,len(offs))).reshape(count,-1)
        j=(np.minimum(clear,limit+0.3)-.19*np.abs(offs)).argmax(1)
        tight=clear[:,len(offs)//2]<limit
        adj=np.where(tight,offs[j],0)
        lo=np.where(tight,adj,-L)
        hi=np.where(tight,adj,R)
        for g in t["cps"]:
            k=g["i"]; a=np.argmin(((p-ref[k])**2).sum(1))
            dot=normal[a]@N[k];dist=(p[a]-ref[k])@N[k]
            if dot<.42:continue
            l=(-g['l']+1.48-dist)/dot
            h=(g['r']-1.48-dist)/dot
            lo[a]=max(l,lo[a]);hi[a]=min(h,hi[a])
        lo[:18]=hi[:18]=0.
        hi=np.maximum(lo,hi)
        A=[];B=[]
        D=sp.diags([1.,-2.,1.],[0,1,2],shape=(count-2,count),format='csr')
        E=sp.diags([-1.,1.],[0,1],shape=(count-1,count),format='csr')
        # Reduce both peak curvature and total heading changes.
        F=sp.diags([-1.,1.],[0,1],shape=(count-3,count-2),format='csr')
        M=sp.vstack([D,F@D*1.35,E*weight],format='csr')
        for k in (0,1):
            A.append(M@sp.diags(normal[:,k]))
            B.append(-M@p[:,k])
        off=boxqp(sp.vstack(A).tocsr(),np.concatenate(B),lo-1e-4,hi+1e-4)
        p=resample(p+normal*off[:,None],3,False)
    return p
def gate_indices(p):
    # Check the chord intersection with each gate in its forward direction.
    gates=[];before=0
    for g in t["cps"]:
        j=g["i"];delta=p-ref[j];a=delta@np.array([N[j,1],-N[j,0]])
        ids=np.where((a[:-1]<0)&(a[1:]>=0)&(np.arange(len(p)-1)>before))[0]
        k=int(ids[np.argmin(np.linalg.norm(delta[ids],axis=1))])
        side=(delta[k]+(delta[k+1]-delta[k])*a[k]/(a[k]-a[k+1]))@N[j]
        if not (-g['l']<side<g['r']):raise ValueError((k,g,side))
        gates.append(k);before=k
    return gates

def encode(p,name):
    s=remap(p);lay=layout(s)
    gates=gate_indices(p)
    n=normals(p,False)[1]; ht=yof(p,lay)
    c=at2(CL,p,s); k=at2(KD,p,s)
    wl,wr=widths(p,n,lay,[1,2,3,4],10,.9)
    fl,fr=[nd.minimum_filter1d(w,3) for w in widths(p,n,lay,[1,2,3,4],14,1.1)]
    line=dict(p=np.c_[p,ht].round(3).tolist(),w=np.c_[wl,wr,fl,fr].tolist(),k=curv(p,False).round(6).tolist(),g=gates)
    print(name,len(p),round(ideal(p,False)[1],2),'grass',int(sum(k==3)),'tight',int(sum(c<1.7)),round(float(c.min()),2),'maxK',round(max(abs(curv(p,False))),3),flush=True)
    (out/('pace_'+name+'.json')).write_text(json.dumps(line,separators=(',',':')),encoding='utf8')
    return line
if __name__=='__main__':
    encode(optimize(initial(),.087,2.35,[1,2,3,4]),"tour")
