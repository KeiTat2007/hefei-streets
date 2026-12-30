# 从两种地表高程里扣掉楼、树、高架，拟合平缓的地面；再互相核对
import sys,math,json,numpy as np
import os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import layout as L, geo as G
from PIL import Image,ImageDraw
from scipy.ndimage import gaussian_filter,map_coordinates
from scipy.optimize import least_squares
from scipy.interpolate import RectBivariateSpline
c=np.load('dem_cop.npz'); X0,Z0,X1,Z1=L.FULL; print('FULL',L.FULL,'Y0',L.Y0)
P=4.0; W,H=int((X1-X0)/P),int((Z1-Z0)/P)
def ras(items):
    im=Image.new('F',(W,H)); d=ImageDraw.Draw(im)
    for p,v in items: d.polygon([((a-X0)/P,(b-Z0)/P) for a,b in p],fill=float(v))
    return np.asarray(im)
Bh=ras([(b['p'],b['n']*b.get('fh',3.1)) for b in L.BLD])
V=ras([(G.strip(L.JAX,24)[0],9.0)])
import fareast,east_data
blur=lambda a,s:gaussian_filter(a,s/P,mode='nearest')
np.save('bh.npy',Bh)
def at(a,x,z): return map_coordinates(a,[(z-Z0)/P-.5,(x-X0)/P-.5],order=1,mode='nearest')
import requests,os
# SRTM 原始 1 角秒格点（opentopodata 每次 100 点）
xs=c['x'][(c['x']>X0)&(c['x']<X1)]; zs=c['z'][(c['z']>Z0)&(c['z']<Z1)]
ZZ,XX=np.meshgrid(zs,xs,indexing='ij'); x,z=XX.ravel(),ZZ.ravel()
Ch=c['h'][np.ix_((c['z']>Z0)&(c['z']<Z1),(c['x']>X0)&(c['x']<X1))].ravel().astype(float)
kx=np.arange(X0-120,X1+241,120.); kz=np.arange(Z0-120,Z1+241,120.)
def basis(x,z):                                        # 120 米一个控制点的双三次 B 样条
    def b(t):
        t=abs(t); return np.where(t<1,2/3-t*t+t**3/2,np.where(t<2,(2-t)**3/6,0))
    bx=b((x[:,None]-kx)/120.); bz=b((z[:,None]-kz)/120.)
    return (bz[:,:,None]*bx[:,None,:]).reshape(len(x),-1)
A=basis(x,z); nk=len(kz),len(kx)
def lap(w):
    R=[]
    I=np.arange(nk[0]*nk[1]).reshape(nk)
    for a,b,d in ((I[:-2],I[1:-1],I[2:]),(I[:,:-2],I[:,1:-1],I[:,2:])):
        r=np.zeros((a.size,I.size)); q=np.arange(a.size); r[q,a.ravel()]=w; r[q,b.ravel()]=-2*w; r[q,d.ravel()]=w; R.append(r)
    return np.vstack(R)
def nsolve(M,h,w,R):
    Mw=M*w[:,None]; return np.linalg.solve(Mw.T@Mw+R.T@R+np.eye(M.shape[1])*1e-6,Mw.T@(h*w))
def fit(h,sig,lam=2.2):
    F=np.stack([at(blur(np.minimum(Bh,cap),sig),x,z) for cap in (25,)]+[at(blur(V,sig),x,z)],1)
    M=np.hstack([A,F]); R=lap(lam); R=np.hstack([R,np.zeros((len(R),F.shape[1]))])
    w=np.ones(len(h))
    for it in range(15):
        s=nsolve(M,h,w,R)
        r=h-M@s; w=np.sqrt(np.where(r>0,.35,1.0)/np.maximum(1,abs(r)/1.5))        # 往上偏的（没建模的树、车棚）看轻
    return s,r,F
s,r,F=fit(Ch,14.); g=A@s[:A.shape[1]]
print('COP 楼系数 高架系数',s[-2:].round(2),'残差',np.percentile(r,[5,25,50,75,95]).round(1))
np.savez('ground_cop.npz',s=s[:A.shape[1]],kx=kx,kz=kz,x=x,z=z,h=Ch,g=g)
gx,gz,cur=L.heights(); cg=map_coordinates(cur,[(z-Z0)/4,(x-X0)/4],order=1)+L.Y0
D=cg-g; print('游戏-拟合 均值 %.2f 标准差 %.2f'%(D.mean(),D.std()))
grid=lambda v:v.reshape(len(zs),len(xs))[::4,::3].round().astype(int)
print('x',xs[::3].round().astype(int)); print('z',zs[::4].round().astype(int)); print('拟合');print(grid(g));print('游戏');print(grid(cg)); print('差');print(grid(D))
print('======== 只信空旷处')
d=L.DEM; hs=np.array(d['h'],float).reshape(d['nz'],d['nx'])
sz_,sx_=np.meshgrid(d['z0']+np.arange(d['nz'])*60,d['x0']+np.arange(d['nx'])*60,indexing='ij'); sx_,sz_=sx_.ravel(),sz_.ravel(); sh=hs.ravel()
ok=(sx_>X0)&(sx_<X1)&(sz_>Z0)&(sz_<Z1); sx_,sz_,sh=sx_[ok],sz_[ok],sh[ok]
cov=blur((Bh>0).astype(np.float32),14.); vb=blur(V/9.0,14.); BB=blur(np.minimum(Bh,25),14.)
AX_=np.concatenate([x,sx_]); AZ_=np.concatenate([z,sz_]); HH=np.concatenate([Ch,sh]); src=np.r_[np.zeros(len(x)),np.ones(len(sx_))]
cv=at(cov,AX_,AZ_); vv=at(vb,AX_,AZ_); bb=at(BB,AX_,AZ_)
op=(cv<.08)&(vv<.08); print('空旷点 COP %d SRTM %d'%((op&(src==0)).sum(),(op&(src==1)).sum()))
w0=np.where(op,1.0,np.where(vv<.08,.18*np.exp(-cv*3),.02))*np.where(src==1,.55,1.0)
Hc=HH-.12*bb                                          # 有楼的地方先扣一点再低权重参考
AA=basis(AX_,AZ_); 
def solve(mask,lam):
    R=lap(lam); rw=np.ones(len(HH))
    for it in range(12):
        w=w0*rw*mask
        s=nsolve(AA,Hc,w,R)
        r=Hc-AA@s; rw=np.sqrt(np.where(r>0,.45,1.)/np.maximum(1,abs(r)/1.2))
    return s,r
rng=np.random.default_rng(1); fold=rng.integers(0,4,len(HH))
s,r=solve(np.ones(len(HH)),.3); g=A@s; D=cg-g
print('游戏-新 均值 %.2f 标准差 %.2f  差>1米 %.0f%% >2米 %.0f%%'%(D.mean(),D.std(),100*(abs(D)>1).mean(),100*(abs(D)>2).mean())); print(grid(g)); print(grid(D))
np.savez('ground.npz',s=s,kx=kx,kz=kz)
rg=np.abs(np.gradient(g.reshape(len(zs),len(xs)),30.8,26.3)); print('新地面坡度 中位 %.1f%% 最大 %.1f%%'%(100*np.median(np.hypot(*rg)),100*np.hypot(*rg).max()))
st=30; ex=np.arange(X0-60,X1+61,st); ez=np.arange(Z0-60,Z1+61,st); EZ,EX=np.meshgrid(ez,ex,indexing='ij')
E=basis(EX.ravel(),EZ.ravel())@s
json.dump(dict(note='地面高程（海拔米，30 米一格）。由 Copernicus GLO-30（2011-2015）和 SRTM GL1（2000）在空旷处的值拟合，楼、树、高架不算；算法 tools/map/dem_fit.py',x0=float(ex[0]),z0=float(ez[0]),step=st,nx=len(ex),nz=len(ez),h=[round(float(v),2) for v in E]),open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'dem_ground.json'),'w',encoding='utf8'),ensure_ascii=False)
np.savez('cmp.npz',x=x,z=z,cop=Ch,game=cg,new=g,xs=xs,zs=zs)
