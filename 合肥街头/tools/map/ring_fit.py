"""地图外一圈的远景楼：从 2026-03-13 卫星图（Esri，1 米一格，只在本机量，不打包）找屋顶，高度按往西北倒的墙面和影子估。
用法: python -X utf8 ring_fit.py <放 ring/z17.png、ring/osm.json 的目录>；写出 ring.json。位置是量的，高度是推断"""
import json,sys,math,os
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
import layout as LY, geo as GG
import numpy as np
from PIL import Image,ImageDraw
from scipy import ndimage as nd
S=sys.argv[1]; X0,Z0=-2300,-1450
A=(-1840,-985,1560,1430); FULL=(-1296,-432,1008,872)
im=np.asarray(Image.open(S+'/ring/z17.png').convert('RGB'),float); H,W,_=im.shape
R,G,B=im[...,0],im[...,1],im[...,2]; lum=im.mean(2); sat=im.max(2)-im.min(2)
osm=json.load(open(S+'/ring/osm.json',encoding='utf8'))
RW=dict(motorway=26,trunk=34,primary=32,secondary=26,tertiary=16)
def ras(fn):
    m=Image.new('L',(W,H)); fn(ImageDraw.Draw(m)); return np.asarray(m)>0
P=lambda p:[(x-X0,z-Z0) for x,z in p]
road=ras(lambda d:[d.line(P(e['p']),fill=1,width=RW[e['t']['highway']]+8) for e in osm if 'highway' in e['t'] and e['t']['highway'] in RW])
wat=ras(lambda d:[d.polygon(P(e['p']),fill=1) for e in osm if e['t'].get('natural')=='water'])
sm=nd.uniform_filter(lum,3)
loc=nd.uniform_filter(lum,61)
veg=(G>R+1)&(G>B+4)&(lum<125)
shadow=sm<np.minimum(62,loc*.72)
roof=(sm>np.maximum(92,loc*1.02))&~veg&~road&~wat&~((G>R+14)&(G>B+14))
roof=nd.binary_opening(roof,np.ones((3,7)))|nd.binary_opening(roof,np.ones((7,3))); roof=nd.binary_closing(roof,np.ones((3,3)))
lab,n=nd.label(roof); out=[]
def rect(ys,xs):
    c=np.array([xs.mean(),ys.mean()]); Q=np.stack([xs,ys],1)-c; best=None
    for a in np.radians(np.arange(-45,45,3)):
        u=Q@[math.cos(a),math.sin(a)]; v=Q@[-math.sin(a),math.cos(a)]
        lo,hi=np.percentile(u,[1,99]); l2,h2=np.percentile(v,[1,99]); s=(hi-lo+1)*(h2-l2+1)
        if best is None or s<best[0]-1e-6: best=(s,a,lo,hi,l2,h2)
    s,a,lo,hi,l2,h2=best; m=c+np.array([math.cos(a),math.sin(a)])*(lo+hi)/2+np.array([-math.sin(a),math.cos(a)])*(l2+h2)/2
    return m,hi-lo+1,h2-l2+1,a,len(xs)/s
def add(ys,xs,dep=0):
    if len(xs)<90: return
    m,w,d,a,f=rect(ys,xs)
    if (f<.55 or max(w,d)>95) and dep<3 and len(xs)>300:           # 连在一起的，沿长边或按行断开
        u=(xs-m[0])*math.cos(a)+(ys-m[1])*math.sin(a) if w>=d else -(xs-m[0])*math.sin(a)+(ys-m[1])*math.cos(a)
        k=u<0
        add(ys[k],xs[k],dep+1); add(ys[~k],xs[~k],dep+1); return
    if min(w,d)<6 or f<.42 or w*d<130: return
    out.append((m,w,d,a,(ys,xs)))
for i,s in enumerate(nd.find_objects(lab),1):
    ys,xs=np.nonzero(lab[s]==i); add(ys+s[0].start,xs+s[1].start)
res=[]; keep=[]
BB=[(min(p[0] for p in b['p']),min(p[1] for p in b['p']),max(p[0] for p in b['p']),max(p[1] for p in b['p'])) for b in LY.BLD]
RD=[(p[0],p[1],r['w']/2+3) for r in LY.ROADS.values() for p in GG.resample(r['line'],8.0)]+[(p[0],p[1],24) for p in GG.resample(LY.JAX,8.0)]
out.sort(key=lambda o:-o[1]*o[2])
sv=np.array([-.52,-.85]); sv/=np.hypot(*sv)
for m,w,d,a,(ys,xs) in out:
    x,z=m+[X0,Z0]
    if not(A[0]<x<A[2] and A[1]<z<A[3]): continue
    if FULL[0]-4<x<FULL[2]+4 and FULL[1]-4<z<FULL[3]+4:
        r=max(w,d)*.5+3                                           # 地图里面只补走不到、又什么都没建的地方
        if LY.inplay(x,z,45) or any(q[0]<x+r and q[2]>x-r and q[1]<z+r and q[3]>z-r for q in BB): continue
        if any(math.hypot(x-p[0],z-p[1])<p[2]+min(w,d)*.5+3 for p in RD): continue
    # 影子和倒过去的墙面：沿西北方向走，数暗的长度
    e=[]
    for t in np.linspace(-.35,.35,7):
        q=m+np.array([math.cos(a),math.sin(a)])*t*w if w>=d else m+np.array([-math.sin(a),math.cos(a)])*t*d
        r0=min(w,d)*.55/max(abs(sv[1]),.3); L=0; miss=0
        for k in np.arange(r0,r0+130,1.0):
            p=q+sv*k; i,j=int(p[1]),int(p[0])
            if not(0<=i<H and 0<=j<W): break
            if sm[i,j]<min(104,loc[i,j]*1.04) and not road[i,j] and not(veg[i,j] and sm[i,j]>66): L=k-r0; miss=0
            else:
                miss+=1
                if miss>5: break
        e.append(L)
    L=float(np.percentile(e,60)); h=min(max(L*.95,6),99); lo,hi=min(w,d),max(w,d)
    if lo>30 and h<14 and not np.median(im[ys,xs])>205: continue        # 空地、停车场
    if w*d>3600 and h>30: continue
    if w*d<230: h=min(h,9)
    if lo>24 and h>45 and hi/lo<1.3 and w*d>1100: h=min(h,60)
    if hi/lo>1.8 and lo<24 and w*d>320: h=max(h,17)
    if abs(math.degrees(a))>16 and w*d<700: a=0.0
    c=np.median(im[ys,xs],0)
    if any(abs(m[0]-q[0])<(w+q[2])*.36 and abs(m[1]-q[1])<(d+q[3])*.36 for q in keep): continue
    keep.append((m[0],m[1],w,d))
    res.append([round(float(x)-.29*h*.5,1),round(float(z)-.22*h*.5,1),round(float(w),1),round(float(d),1),round(math.degrees(a)),round(h),[int(v) for v in c]])
res=[r for r in res if r[5]>8 or r[2]*r[3]>420]                     # 又矮又小的从路上看不见
HW=[[RW[e['t']['highway']],[[round(q) for q in p] for p in e['p']]] for e in osm if e['t'].get('highway') in RW and 'tunnel' not in e['t']]
json.dump(dict(b=res,road=HW),open(HERE+'/ring.json','w'),separators=(',',':'))
hs=np.array([r[5] for r in res]); print(n,len(res),np.percentile(hs,[10,25,50,75,90,97]))
V=Image.fromarray(im.astype('uint8')); D=ImageDraw.Draw(V)
for x,z,w,d,a,h,c in res:
    r=math.radians(a); u=np.array([math.cos(r),math.sin(r)]); v=np.array([-u[1],u[0]]); o=np.array([x+.145*h-X0,z+.11*h-Z0])
    q=[tuple(o+u*sx*w/2+v*sz*d/2) for sx,sz in((-1,-1),(1,-1),(1,1),(-1,1))]
    D.line(q+q[:1],fill=(255,0,0) if h>40 else (255,220,0) if h>18 else (0,255,255),width=2)
V.crop((460,1000,1010,1900)).resize((1100,1800)).save(S+'/ring/d1.jpg'); V.crop((1600,2320,2700,2880)).resize((1650,840)).save(S+'/ring/d2.jpg')
