# 되읽기: 섹터 검산·바뀐 범위·소리 불변·장면마다 화면을 다시 그려 의도한 글자와 대조·남은 원문 제목 찾기
import sys,json,struct,pickle,numpy as np;sys.path.insert(0,'tools');import mdisc,subs,mkg,frame,cdmode1,build,art,voice
from concurrent.futures import ProcessPoolExecutor
def edc(r):
    a=open(mdisc.P,'rb');b=open(build.OUT,'rb');a.seek(r[0]*2352);b.seek(r[0]*2352);A=a.read((r[1]-r[0])*2352);B=b.read((r[1]-r[0])*2352);c=[];bad=0
    for i in range(len(A)//2352):
        x=A[i*2352:i*2352+2352];y=B[i*2352:i*2352+2352]
        if x!=y: c.append(r[0]+i);bad+=x[:16]!=y[:16] or bytes(cdmode1.fix(bytearray(y)))!=y
    return c,bad
def film(a):
    n,k=a;o=mdisc.Disc();d=mdisc.Disc(build.OUT);b=d.get(n);c=o.get(n);L=subs.load()[k];st,_=mkg.scan(b);so,_=mkg.scan(c);e=[];assert list(st)==list(so)
    S=set(j for s in st for j in range(s,s+10));au=all(b[i*2048:i*2048+2048]==c[i*2048:i*2048+2048] for i in range(len(b)//2048) if i not in S)
    crop=3 if any('/' in t for *_,t in L) else 1;seen=set();im={};mx=0;low=255
    for i,s in enumerate(st[:-1]):
        t=(i+.5)*subs.DT;j=next((j for j,(x,y,_) in enumerate(L) if x<=t<y),None);f=b[s*2048:s*2048+20480];m=np.frombuffer(f[0x190:0x690],'>u2')&0x7ff;z=struct.unpack('>H',f[8:10])[0]
        if m.max()*32>=z or z>0x5000: e.append(('타일 범위',n,i))
        if j is None: continue
        seen.add(j);F=frame.rend(f);bm=subs.band(L[j][2],crop+1);h=len(bm);B=F[192-h:192]
        w=B.min(2);
        if ((B.max(2)>0)!=(bm>0)).any(): e.append(('글자 다름',n,i))
        low=min(low,int(w[bm>0].min()))
        G=frame.rend(c[s*2048:s*2048+20480]);df=np.abs(F[40:192-h].astype(int)-G[40:192-h]).max(2);mx=max(mx,float((df>40).mean()))
        if j not in im and t>(L[j][0]+min(L[j][1],L[j][0]+3))/2-.3: im[j]=F[40:200]
    if len(seen)!=len(L): e.append(('안 뜬 자막',n,set(range(len(L)))-seen))
    if not au: e.append(('소리 바뀜',n))
    return n,k,e,round(mx,3),low,im
def audio(a):
    "소리만 재생하는 파일: 묶음을 되읽어 화면 글자를 다시 만들고 의도와 대조"
    n,k=a;o=mdisc.Disc();d=mdisc.Disc(build.OUT);b=d.get(n);c=o.get(n);L=subs.load()[k];st,_=mkg.scan(c);S=set(j for s in st[::2] for j in range(s,s+10));e=[]
    if any(b[i*2048:i*2048+2048]!=c[i*2048:i*2048+2048] for i in range(len(b)//2048) if i not in S): e.append(('소리 바뀜',n))
    B=np.zeros((32,256),'u1');vis=np.zeros_like(B)
    for q,j in enumerate(voice.plan(st,L)):
        p=b[st[2*q]*2048:][:20480];assert p[:4]==b'TXS1'
        for i in range(struct.unpack('>H',p[4:6])[0]):
            x=p[6+i*12:18+i*12];h=struct.unpack('>H',x[:2])[0]
            if h in(0x8001,0x8003): B[:]=0;vis=np.zeros_like(B)
            elif h==0x8002: vis=B.copy()
            else: r,m=divmod(h,32);B[r*8:r*8+8,m*8:m*8+8]=np.unpackbits(np.frombuffer(x[2:10],'u1')).reshape(8,8)
        if (vis!=(voice.bitmap(L[j][2]) if j is not None else 0)).any(): e.append(('글자 다름',n,q))
    return e
def left(n):
    d=mdisc.Disc(build.OUT);b=d.get(n);r=[s for s in mkg.scan(b)[0]] if n.endswith('MKG') else [o for o,_ in frame.meg(b)];h=[]
    P=[pickle.load(open('work/ref.pkl','rb'))]
    for i,s in enumerate(r):
        f=b[s*2048:s*2048+20480]
        if len(f)<20480: continue
        x=art.full(f)[art.R].mean(2);x=x-x.mean()
        c=float((x*P[0]).sum()/np.sqrt((x*x).sum()+1e-6))
        if c>.45: h.append((n,i,round(c,2)))
    return h
if __name__=='__main__':
    d=mdisc.Disc();same=json.load(open('work/same.json'));S=subs.load();N=265897;AU=set(json.load(open('data/audio_only.json')))
    o=d.get('OPE/MENU.MEG');A=np.clip((art.full(o[2048:2048+20480])[art.R].min(2)-90)/150,0,1);A=A-A.mean();pickle.dump(A/np.sqrt((A*A).sum()),open('work/ref.pkl','wb'))
    with ProcessPoolExecutor(12) as ex:
        E=ex.map(edc,[(i,min(N,i+6000)) for i in range(0,N,6000)]);T=[(f,r.split('/')[-1][:-4]) for f,r in same.items() if r.split('/')[-1][:-4] in S];TA=[x for x in T if x[0] in AU];T=[x for x in T if x[0] not in AU];Q=ex.map(film,T);V=ex.map(audio,TA);Z=ex.map(left,[f for f in d.files if f.endswith(('MKG','MEG'))])
        C=[];bad=0
        for c,x in E: C+=c;bad+=x
        own=set(range(16))
        for f in list(dict(T))+list(dict(TA))+[x+'.MEG' for x in ('OPE/MENU','OPE/CMENU','OPE/OPE2','OPE/OPE3','END/END2','OPE/SMENU','SYS/SYS1','SYS/SYS2','SYS/SYS3','SYS/SYS4','SYS/SYS5','SYS/WRN')]: l,n=d.files[f];own|=set(range(l,l+(n+2047)//2048))
        print('바뀐 섹터',len(C),'검산 이상',bad,'고친 파일 밖',len(set(C)-own));R=list(Q);er=[x for r in R for x in r[2]];print('자막 파일',len(R),'이상',len(er),er[:5]);print('그림 달라진 비율 큰 것',sorted(((r[3],r[1]) for r in R),reverse=True)[:5],'글자색 최저',min(r[4] for r in R));print('남은 원문 제목 의심',[y for z in Z for y in z][:20])
    v=[x for r in V for x in r];print('소리만 재생하는 파일',len(TA),'이상',len(v),v[:5])
    im=[];done=set()
    for r in R:
        if r[1] not in done: done.add(r[1]);im+=[(r[1],j,a) for j,a in sorted(r[5].items())]
    print('자막 견본',len(im),'/',sum(map(len,S.values())));from PIL import Image
    for p in range(0,len(im),70):
        W=Image.new('RGB',(7*272,10*172),(60,0,60))
        for q,(k,j,a) in enumerate(im[p:p+70]): W.paste(Image.fromarray(a),(q%7*272+8,q//7*172))
        W.save(f'work/v{p//70}.png')
