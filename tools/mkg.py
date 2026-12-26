# MKG(영상+소리) 풀기. 단위 = [빈 섹터 0~2][소리 16섹터: L,R 2KB 교대, 부호-크기 8비트, 32.55kHz, 끝 바이트 FF][장면 10섹터 ×2]
import sys,numpy as np;sys.path.insert(0,'C:/claude/project/yumemi-mcd-kr-patch/tools')
FR=20480
def scan(b):
    N=len(b)//2048; st=[]; i=0
    while i<N:
        h=b[i*2048:i*2048+16]
        t=np.frombuffer(b[i*2048+0x1d0:i*2048+0x1d0+400],'>u2').astype(int)&0x7ff
        if h[:2]==b'\0\x10' and h[4:6]==b'\x4e\xb0': st.append(i); i+=10
        else: i+=1
    v=set(j for s in st for j in range(s,s+10)); runs=[]
    for i in range(N):
        if i in v: continue
        if runs and runs[-1][-1]==i-1: runs[-1].append(i)
        else: runs.append([i])
    return st,runs
def audio(b):
    st,runs=scan(b); L=[];R=[];odd=[]
    for r in runs:
        if len(r)<16:
            if len(r)>2: odd.append(len(r))
            continue
        r=r[-32:] if len(r)>=32 else r[-16:]
        for k in range(0,len(r),2):
            for c,o in ((0,L),(1,R)):
                a=np.frombuffer(b[r[k+c]*2048:r[k+c]*2048+2048],'u1').astype('i2'); a=np.where(a&128,a&127,-(a&127)); a[a==127]=0 if False else a[a==127]; o.append(a)
        L[-1]=L[-1].copy();R[-1]=R[-1].copy();L[-1][-1]=L[-1][-2];R[-1][-1]=R[-1][-2]
    return np.stack([np.concatenate(L),np.concatenate(R)],1)*256,st,odd
