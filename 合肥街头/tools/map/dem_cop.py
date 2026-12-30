# 从公开的 Copernicus GLO-30 (DSM, 2011-2015) COG 里只读需要的几块；同范围取 SRTM/ASTER(opentopodata) 对照
import struct,zlib,requests,numpy as np,math
U='https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N31_00_E117_00_DEM/Copernicus_DSM_COG_10_N31_00_E117_00_DEM.tif'
rd=lambda a,n:requests.get(U,headers={'Range':f'bytes={a}-{a+n-1}'},timeout=60).content
h=rd(0,65536); assert h[:2]==b'II'; ifd=struct.unpack('<I',h[4:8])[0]; n=struct.unpack('<H',h[ifd:ifd+2])[0]; T={}
sz={1:1,2:1,3:2,4:4,5:8,12:8,11:4}; f={3:'H',4:'I',12:'d',11:'f',2:'s',1:'B'}
for i in range(n):
    t,ty,c,v=struct.unpack('<HHII',h[ifd+2+i*12:ifd+14+i*12]); L=sz[ty]*c
    b=h[ifd+10+i*12:ifd+14+i*12][:L] if L<=4 else (h[v:v+L] if v+L<=len(h) else rd(v,L))
    T[t]=b if ty==2 else struct.unpack('<%d%s'%(c,f.get(ty,'B')),b) if ty in f else b
W,H,tw,th=T[256][0],T[257][0],T[322][0],T[323][0]; print(W,H,tw,th,'压缩',T[259],'预测',T.get(317),T[33550],T[33922])
sx,sy=T[33550][:2]; X0,Y0=T[33922][3:5]
LAT0,LON0=31.8411,117.2579; MX=111320*math.cos(math.radians(LAT0)); MZ=110870
la=lambda z:LAT0-z/MZ; lo=lambda x:LON0+x/MX
c0,c1=int((lo(-1900)-X0)/sx)-2,int((lo(1500)-X0)/sx)+3; r0,r1=int((Y0-la(-1200))/sy)-2,int((Y0-la(1300))/sy)+3
A=np.zeros((r1-r0,c1-c0),np.float32); nt=-(-W//tw)
for ty in range(r0//th,(r1-1)//th+1):
    for tx in range(c0//tw,(c1-1)//tw+1):
        k=ty*nt+tx; d=zlib.decompress(rd(T[324][k],T[325][k])); a=np.frombuffer(d,np.uint8).reshape(th,tw*4)
        if T.get(317,(1,))[0]==3:
            a=np.cumsum(a,1,dtype=np.uint8).reshape(th,4,tw)[:,::-1].transpose(0,2,1).copy(); a=np.frombuffer(a.tobytes(),'<f4').reshape(th,tw)
        else: a=np.frombuffer(d,'<f4').reshape(th,tw)
        for r in range(max(r0,ty*th),min(r1,ty*th+th)):
            s,e=max(c0,tx*tw),min(c1,tx*tw+tw); A[r-r0,s-c0:e-c0]=a[r-ty*th,s-tx*tw:e-tx*tw]
# 像元中心
x=(X0+(np.arange(c0,c1)+.5)*sx-LON0)*MX; z=(LAT0-(Y0-(np.arange(r0,r1)+.5)*sy))*MZ
np.savez('cop.npz',x=x,z=z,h=A); print(A.shape,A.min(),A.max(),x[0],x[-1],z[0],z[-1],np.diff(x)[0],np.diff(z)[0])
