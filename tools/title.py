# 제목 바꾸기: 글자 없는 같은 구도 배경 B 로 원래 장면 = (1-s·a)(kB+c)+s·a·255 를 맞춘 뒤 a(원래 글자)를 한글 글자로 바꿔 다시 그림
import sys,pickle,numpy as np,cv2;sys.path.insert(0,'tools');import art,frame,mkg
R=art.R; SG=(0,.6,1,1.5,2,2.5,3,3.7,4.5,5.5,7,9)
def bl(A,s): return A if s==0 else cv2.GaussianBlur(A,(0,0),s)
def fit(F,BA,A):
    best=None; f=F[R]
    for sg in SG:
        a0=bl(A,sg)[R]
        for s in np.arange(.05,1.01,.05):
            a=a0*s; w=(1-a)[...,None]; Y=f-255*a[...,None]
            for bi,B in enumerate(BA):
                b=B[R]; x=w*b; e=0; kc=[]
                for ch in range(3):
                    X=np.stack([x[...,ch].ravel(),w[...,0].ravel()],1); sol=np.linalg.solve(X.T@X+1e-3*np.eye(2),X.T@Y[...,ch].ravel()); e+=float(((X@sol-Y[...,ch].ravel())**2).mean()); kc.append(sol)
                if best is None or e<best[0]: best=(e,sg,float(s),bi,np.array(kc))
    return best
def align(S,T,A,H):
    g=lambda F:cv2.GaussianBlur(np.minimum(F.mean(2),150).astype('f4'),(0,0),1.2)
    m=(cv2.dilate((bl(A,2)>.1).astype('u1'),np.ones((3,3)))==0); m[96:128,50:206]=0
    c,H=cv2.findTransformECC(g(T),g(S),H.copy(),cv2.MOTION_HOMOGRAPHY,(3,300,1e-6),m.astype('u1'),3); return H,c
def redo(raw,BA,A,K):
    F=art.full(raw); e,sg,s,bi,kc=fit(F,BA,A); bg=BA[bi]*kc[:,0]+kc[:,1]; ao=np.clip(bl(A,sg)*s,0,1); an=np.clip(bl(K,sg)*s,0,1)
    old=cv2.dilate((ao>.03).astype('u1'),np.ones((3,3),'u1'))>0
    base=np.where(old[...,None],bg,F); N=np.clip(base*(1-an[...,None])+255*an[...,None],0,255); ch=(old|(an>.03))
    cells=[r*32+c for r in range(18) for c in range(32) if ch[r*8:r*8+8,c*8:c*8+8].any()]
    return art.put(raw,N,cells),(round(e),sg,round(s,2),bi,np.round(kc[:,0],2).tolist())
def job(a): return redo(*a)
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    d,out,K,A,O,E,st,ste,op,en,co,ce,cor=art.run(); BH=[np.mean(O[452:455],0)]; src=E[784]; H=np.eye(3,dtype='f4'); BE={}
    for t in range(785,801):
        H,c=align(src,E[t],A,H); BE[t]=[cv2.warpPerspective(src,H,(256,144),flags=cv2.INTER_NEAREST|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REPLICATE)]; print('엔딩 배경 맞춤',t,round(c,3))
    lastE=BE[800]
    J=[];N=[]
    def add(n,b,s,B): J.append((bytes(b[s*2048:s*2048+20480]),B,A,K));N.append((n,s))
    for i in range(456,len(st)): add('OPE/OPE_OPE1.MKG',op,st[i],BH)
    for i in range(786,len(ste)): add('END/END_END1.MKG',en,ste[i],BE.get(i,lastE))
    for n,k in (('OPE/MENU',range(6)),('OPE/CMENU',range(12,21)),('OPE/OPE2',range(9)),('OPE/OPE3',range(9)),('END/END2',range(4))):
        b=d.get(n+'.MEG');r=frame.meg(b)
        for i in k: add(n+'.MEG',b,r[i][0],lastE if n=='END/END2' else BH)
    U={};Z=[]
    for j in J: U.setdefault(j[0][0x110:],len(U)) if 0 else None
    keys=[j[0][0x110:] for j in J];first={}
    for i,k in enumerate(keys): first.setdefault(k,i)
    with ProcessPoolExecutor(12) as ex: Y=dict(zip(first.values(),ex.map(job,[J[i] for i in first.values()])))
    P={}
    for i,k in enumerate(keys):
        g,info=Y[first[k]]; P[N[i]]=J[i][0][:0x110]+g[0x110:]
        if first[k]==i: print(N[i],info)
    pickle.dump(P,open('work/title.pkl','wb')); from PIL import Image
    I=[art.full(P[N[i]]) for i in first.values()];o=[art.full(J[i][0]) for i in first.values()];print(len(I),'종류 /',len(P))
    W=Image.new('RGB',(8*256,-(-len(I)//8)*146))
    for j,x in enumerate(I): W.paste(Image.fromarray(x.astype('u1')),(j%8*256,j//8*146))
    W.save('work/t1.png')
