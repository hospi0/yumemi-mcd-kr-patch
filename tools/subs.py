# 자막: 자막이 나오는 동안 그림 맨 아래 1줄(8점) 또는 3줄(24점)을 검은 띠로 바꾸고, 빈 배치표 마지막 줄까지 써서 글자를 놓는다(코드 수정 없음)
import sys,json,struct,numpy as np;sys.path.insert(0,'tools');import mkg,frame
from PIL import Image,ImageDraw,ImageFont
import re
F=ImageFont.truetype('C:/claude/utils/font/Galmuri-v2.40.3/Galmuri11.ttf',12);DT=16384/32552/2;MAXT=(20480-0x690)//32
def fix(t):
    t=re.sub(r'([,.?!…]) +',r'\1',t); return t
PAD={',':3,'.':3,'?':3,'!':3,'…':3}
def width(t):
    w=0
    for i,c in enumerate(t): w+=F.getlength(c)+(PAD.get(c,0) if i+1<len(t) and t[i+1] not in ',.?!…"' else 0)
    return int(round(w))
def band(text,rows):
    "rows*8 높이 띠에 글자(1=흰색)"
    L=[fix(x) for x in text.split('/')]; H=rows*8; im=Image.new('1',(256,H)); d=ImageDraw.Draw(im); y=(H-14*len(L)+2)//2+(0 if len(L)==1 else 1)
    for l in L:
        x=(256-width(l))//2; assert x>=4,(l,width(l))
        for i,c in enumerate(l):
            d.text((x,y),c,font=F,fill=1); x+=int(round(F.getlength(c)))+(PAD.get(c,0) if i+1<len(l) and l[i+1] not in ',.?!…"' else 0)
        y+=14
    return np.array(im).astype('u1')
def compose(f,bm,crop):
    "f=장면 20480바이트, bm=(crop+1)*8 × 256 비트맵 또는 None(검은 띠만)"
    f=bytearray(f); m=np.frombuffer(bytes(f[0x190:0x690]),'>u2').astype(int).copy(); T=frame.tiles(bytes(f)).copy(); P=np.frombuffer(bytes(f[0x110:0x190]),'>u2').astype(int).copy(); keep=32+(18-crop)*32
    assert (m[32:32+576]&0x7ff).tolist()==list(range(1,577)) and not m[608:].any() and not m[:32].any()
    m[keep:]=0; T=T[:1+(18-crop)*32]; cells=[]
    if bm is not None:
        q=np.stack([P>>1&7,P>>5&7,P>>9&7],1); lo=q.min(1).copy(); lo[[0,16,32,48]]=-1; w=int(lo.argmax()); ln=w//16; pl=m[32:keep]>>13&3
        if lo[w]<6:   # 흰색 없음: 가장 덜 쓰는 색을 가까운 색으로 옮기고 흰색으로
            best=None
            for k in range(4):
                px=T[1:][pl==k]; c=np.bincount(px.ravel(),minlength=16) if len(px) else np.zeros(16,int)
                for i in range(1,16):
                    o=[j for j in range(1,16) if j!=i]; dd=((q[k*16+np.array(o)]-q[k*16+i])**2).sum(1); s=int(c[i])*int(dd.min()); 
                    if best is None or s<best[0]: best=(s,k,i,o[int(dd.argmin())])
            _,ln,i,j=best; X=T[1:]; X[(pl==ln)[:,None,None]&(X==i)]=j; w=ln*16+i
        P[w]=0xeee; v=w%16; R=bm.shape[0]//8; seen={}
        for r in range(R):
            for c in range(32):
                b=bm[r*8:r*8+8,c*8:c*8+8]
                if b.any():
                    k=b.tobytes()
                    if k not in seen: seen[k]=len(cells); cells.append(b*v)
                    m[(20-R)*32+r*32+c if 0 else (20-R+r)*32+c]=(1+len(T)-1+seen[k])|ln<<13|0
        over=len(T)+len(cells)-MAXT
        if over>0:   # 비슷한 그림 타일끼리 합침
            q7=np.concatenate([q]); pal=q7[(pl[:,None,None]*16+T[1:])].reshape(len(pl),-1).astype('f4'); s=(pal**2).sum(1); D=s[:,None]+s[None]-2*pal@pal.T; D[np.tril_indices(len(D))]=1e9
            gone={}; used=set()
            for z in np.argsort(D,axis=None)[:4000]:
                a,b=divmod(int(z),len(D))
                if a in gone or b in gone or b in used: continue
                gone[b]=a; used.add(a)
                if len(gone)>=over: break
            assert len(gone)>=over; al=np.full(len(T)+len(cells),-1); n=1; al[0]=0; keepT=[T[0]]
            for a in range(len(pl)):
                if a not in gone: al[a+1]=n; n+=1; keepT.append(T[a+1])
            for b,a in gone.items(): al[b+1]=al[a+1]
            for i in range(len(cells)): al[len(T)+i]=n; n+=1
            m2=m.copy()
            for i in range(640):
                t=m[i]&0x7ff
                if t:
                    pb=m[32+gone[t-1]]&0x6000 if t<len(T) and (t-1) in gone else m[i]&0x6000
                    m2[i]=(m[i]&0x9800)|pb|al[t]
            m=m2; T=np.stack(keepT); compose.merge+=len(gone); compose.mf+=1
        T=np.concatenate([T,np.stack(cells)]) if cells else T
    n=len(T); assert n<=MAXT,(n,MAXT); t=T.astype('u1').reshape(-1,2); f[8:10]=struct.pack('>H',n*32); f[0x110:0x190]=P.astype('>u2').tobytes(); f[0x190:0x690]=m.astype('>u2').tobytes(); f[0x690:]=((t[:,0]<<4|t[:,1]).astype('u1').tobytes()).ljust(20480-0x690,b'\0'); assert len(f)==20480
    return bytes(f)
compose.merge=0;compose.mf=0
def load():
    S={}
    for l in open('data/subs.txt',encoding='utf8'):
        if l.strip() and l[0]!='#': k,a,b,t=l.rstrip('\n').split(' ',3); S.setdefault(k,[]).append((float(a),float(b),t))
    return S
def film(b,L):
    st,_=mkg.scan(b); b=bytearray(b); crop=3 if any('/' in t for *_,t in L) else 1; a0,b1=L[0][0],L[-1][1]; bms=[band(t,crop+1) for *_,t in L]; n=0
    for i,s in enumerate(st):
        if i==len(st)-1: continue   # 끝난 뒤 화면에 멈춰 남는 장면엔 자막을 두지 않음
        c=(i+.5)*DT
        if c<a0-DT or c>b1+DT/2: continue
        k=next((j for j,(x,y,_) in enumerate(L) if x<=c<y),None); f=bytes(b[s*2048:s*2048+20480]); b[s*2048:s*2048+20480]=compose(f,None if k is None else bms[k],crop); n+=1
    return bytes(b),n
