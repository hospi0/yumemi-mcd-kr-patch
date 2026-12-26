# 장면 1장(머리 0x10 형식) 그리기: 배치표 0x190(20줄×32), 팔레트 0x110(4벌×16), 타일 = 머리+6 위치, 겹침 기록 0x20~(16바이트×15)
import struct,numpy as np
def tiles(f):
    o,n=struct.unpack('>HH',f[6:10]); a=np.frombuffer(f[o:o+n],'u1'); a=a[:len(a)//32*32]; return np.stack([a>>4,a&15],1).reshape(-1,8,8)
def pal(f):
    p=np.frombuffer(f[0x110:0x190],'>u2').astype(int); return (np.stack([p>>1&7,p>>5&7,p>>9&7],1)*255//7).astype('u1')
def rend(f,ov=True):
    T=tiles(f);C=pal(f);im=np.zeros((224,256),int); im[:]=0; cells={}
    m=np.frombuffer(f[0x190:0x690],'>u2').astype(int)
    for i,e in enumerate(m): cells[(4+i//32,i%32)]=e
    out=C[np.zeros((224,256),int)]
    def put(r,c,e,tr):
        t=e&0x7ff
        if t>=len(T) or not(0<=r<28): return
        p=T[t]; p=p[:,::-1] if e&0x800 else p; p=p[::-1] if e&0x1000 else p; q=C[(e>>13&3)*16+p]; s=out[r*8:r*8+8,c*8:c*8+8]; s[p>0]=q[p>0]
    for (r,c),e in cells.items(): put(r,c,e,1)
    if ov:
        for k in range(15):
            h=f[0x20+k*16:0x30+k*16]; fl=h[0];o,n=struct.unpack('>HH',h[2:6])
            for j in range(n):
                q=0x190+o+j*4
                if q+4>len(f): break
                a,e=struct.unpack('>HH',f[q:q+4]); a+=0x100; put(a//64,a//2%32,e,1)
    return out
def meg(b):
    n=struct.unpack('>H',b[:2])[0]; z=struct.unpack('>%dH'%n,b[16:16+2*n]); o=1+struct.unpack('>H',b[2:4])[0]; r=[]
    for q in z: r.append((o,q)); o+=q
    return r
