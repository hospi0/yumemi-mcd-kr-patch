# 타이틀(나타남·흐려짐 포함)과 세이브 안내문 다시 그리기 → work/art.pkl {파일: 새 바이트}
import sys,struct,pickle,numpy as np,cv2;sys.path.insert(0,'tools');import mdisc,frame,mkg
from PIL import Image,ImageDraw,ImageFont
G='C:/claude/utils/font/Galmuri-v2.40.3/Galmuri11.ttf'
def aa(text,font,z,wx=1.,var=None):
    f=ImageFont.truetype(font,int(z*8)); 
    if var: f.set_variation_by_axes([var])
    b=f.getbbox(text); im=Image.new('L',(b[2]-b[0],b[3]-b[1])); ImageDraw.Draw(im).text((-b[0],-b[1]),text,font=f,fill=255); im=im.resize((round(im.width*wx/8),round(im.height/8)),Image.BOX); return np.asarray(im).astype('f4')/255
def full(f): return frame.rend(f)[40:184].astype('f4')
def put(f,rgb,cells):
    "그림 영역(144×256) 가운데 cells 칸을 rgb 로: 팔레트 4벌 중 오차 적은 것"
    f=bytearray(f); C=frame.pal(bytes(f)).astype('f4').reshape(4,16,3); m=np.frombuffer(bytes(f[0x1d0:0x1d0+1152]),'>u2').astype(int).copy()
    for i in cells:
        r,c=divmod(i,32); q=rgb[r*8:r*8+8,c*8:c*8+8]; d=((q[None,:,:,None]-C[:,None,None])**2).sum(-1); k=d.argmin(-1); e=np.take_along_axis(d,k[...,None],-1)[...,0].sum((1,2)); p=int(e.argmin()); t=k[p].astype('u1').reshape(-1,2); o=0x690+(i+1)*32; assert m[i]&0x7ff==i+1
        f[o:o+32]=(t[:,0]<<4|t[:,1]).tobytes(); m[i]=p<<13|(i+1)
    f[0x1d0:0x1d0+1152]=m.astype('>u2').tobytes(); return bytes(f)
R=(slice(6,92),slice(16,240))        # 원래 제목이 있는 자리(그림 안 좌표)
def title():
    t=aa('몽견관 이야기','C:/Windows/Fonts/NotoSerifKR-VF.ttf',38,1,900); h,w=t.shape; s=min(1.,212/w); 
    if s<1: t=cv2.resize(t,(round(w*s),round(h*min(1,s*1.12))),interpolation=cv2.INTER_AREA)
    a=np.zeros((144,256),'f4'); h,w=t.shape; y=52-h//2; x=128-w//2; a[y:y+h,x:x+w]=t; return a
def model(F,A,B):
    "F ≈ (B*k+c) + g*(255-…)*흐림(A,σ): k,g,σ 맞춤"
    best=None; f=F[R]; b=B[R]
    for sg in (0,.8,1.5,2.5,3.5,5,7,10):
        a=(A if sg==0 else cv2.GaussianBlur(A,(0,0),sg))[R]; x=np.stack([(b*(1-a[...,None])).ravel(),(1-a[...,None]).repeat(3,2).ravel(),(a[...,None]*np.ones(3)).ravel()],1); w,*_=np.linalg.lstsq(x,f.ravel(),rcond=None); e=float(((x@w-f.ravel())**2).mean())
        if best is None or e<best[0]: best=(e,sg,w)
    return best
def run():
    d=mdisc.Disc(); out={}; K=title(); rep=[]
    op=d.get('OPE/OPE_OPE1.MKG'); st,_=mkg.scan(op); mv=lambda b,s:bytes(b[s*2048:s*2048+20480])
    O=[full(mv(op,s)) for s in st]
    o3=d.get('OPE/OPE3.MEG'); r3=frame.meg(o3); last=full(o3[r3[-1][0]*2048:][:20480])
    en=d.get('END/END_END1.MKG'); ste,_=mkg.scan(en); E=[full(mv(en,s)) for s in ste]
    def white(F): return (F[R].min(2)>200).mean()
    ref=O[-1]; A=np.zeros((144,256),'f4'); m=ref.min(2); A[R]=np.clip((m[R]-90)/150,0,1)
    # 제목 글자 상관으로 장면 고르기
    a=A[R]-A[R].mean()
    def cor(F): x=F[R].mean(2); x=x-x.mean(); return float((x*a).sum()/np.sqrt((x**2).sum()*(a**2).sum()+1e-6))
    co=[cor(F) for F in O]; ce=[cor(F) for F in E]; print('오프닝 제목 상관',[(i,round(c,2)) for i,c in enumerate(co) if c>.35][:60]); print('엔딩',[(i,round(c,2)) for i,c in enumerate(ce) if c>.35][:60])
    return d,out,K,A,O,E,st,ste,op,en,co,ce,cor
if __name__=='__main__':
    d,out,K,A,O,E,st,ste,op,en,co,ce,cor=run()
    for n in ('OPE/MENU','OPE/CMENU','OPE/OPE2','OPE/OPE3','END/END2'):
        b=d.get(n+'.MEG'); print(n,[round(cor(full(b[o*2048:][:20480])),2) for o,_ in frame.meg(b)])
    I=[O[i] for i in range(436,476,2)]+[E[i] for i in range(790,814,2)]
    W=Image.new('RGB',(8*240,4*136))
    for j,x in enumerate(I[:32]): W.paste(Image.fromarray(x.astype('u1')).resize((240,135)),(j%8*240,j//8*136))
    W.save('work/t1.png'); Image.fromarray((K*255).astype('u1')).resize((768,432)).save('work/t2.png')
