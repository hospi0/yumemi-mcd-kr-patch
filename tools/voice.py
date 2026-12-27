# 소리만 재생하는 MKG(원래 «Now Speaking» 임시 그림, 화면에 안 나옴)의 자막.
# 0.5초 묶음의 첫 장면 자리에 'TXS1'+개수+12바이트 묶음들을 넣고, 서브·메인 CPU 의 덧붙인 코드가 그림 아래 23~26줄에 글자만 쓴다.
import sys,json,struct,numpy as np;sys.path.insert(0,'tools');import subs,mkg,asm68
from PIL import Image,ImageDraw
LEAD=.55   # 묶음 k 가 화면에 닿는 때의 소리 시각 = 2k*DT + LEAD
def bitmap(t):
    L=[subs.fix(x) for x in t.split('/')];assert len(L)<=2,t
    im=Image.new('1',(256,32));d=ImageDraw.Draw(im);y=4
    for l in L:
        x=(256-subs.width(l))//2;assert x>=4,(l,)
        for i,c in enumerate(l): d.text((x,y),c,font=subs.F,fill=1);x+=int(round(subs.F.getlength(c)))+(subs.PAD.get(c,0) if i+1<len(l) and l[i+1] not in ',.?!…"' else 0)
        y+=14
    return np.array(im).astype('u1')
def packets(t):
    if t is None: return [struct.pack('>H10x',0x8003)]
    b=np.packbits(bitmap(t),axis=1);P=[struct.pack('>H10x',0x8001)]
    for r in range(4):
        for c in range(32):
            k=b[r*8:r*8+8,c].tobytes()
            if any(k): P.append(struct.pack('>H',r*32+c)+k+b'\0\0')
    return P+[struct.pack('>H10x',0x8002)]
def plan(st,L):
    "묶음마다 보일 자막 번호(None=없음). 모든 자막이 적어도 한 묶음은 나와야 함"
    n=len(st)//2;R=[];L=[(a,min(L[i+1][0] if i+1<len(L) else 1e9,max(b+.2,a+1.8+(.4 if a<LEAD else 0))),t) for i,(a,b,t) in enumerate(L)]
    for k in range(n):
        t=2*k*subs.DT+LEAD;j=next((j for j,(a,b,_) in enumerate(L) if (0 if j==0 and a<LEAD else a)<=t<b),None);R.append(j)
    assert set(R)-{None}==set(range(len(L))),(L,R);return R
def film(b,L):
    st,_=mkg.scan(b);b=bytearray(b);assert all(st[i+1]==st[i]+10 for i in range(0,len(st),2));last=None
    for k,j in enumerate(plan(st,L)):
        P=[] if j==last else packets(None if j is None else L[j][2]);last=j
        x=b'TXS1'+struct.pack('>H',len(P))+b''.join(P);assert len(x)<=20480;s=st[2*k]*2048;b[s:s+20480]=x.ljust(20480,b'\0')
    return bytes(b),len(st)//2
def code(sys32):
    "디스크 0~15 섹터(부팅·프로그램) 고치기"
    s=bytearray(sys32);r=lambda f,o:asm68.assemble(open(f'asm/{f}.s',encoding='utf8').read(),o)
    m,ms=r('main',0xff0156);a,ss=r('sub',0x96b0);M=0x200-0xff0000;S=0x2000-0x6000
    def put(o,old,new): assert s[o:o+len(old)]==old and len(old)==len(new),(hex(o),s[o:o+len(old)].hex());s[o:o+len(new)]=new
    pc=lambda op,at,to:struct.pack('>Hh',op,to-at-2)
    put(0xff0156+M,b'\x4e\x71'*(len(m)//2),m);put(0x96b0+S,bytes(len(a)),a)
    put(0xff08e6+M,bytes.fromhex('4eba03c4'),pc(0x4eba,0xff08e6,ms['hook']))
    put(0x7f86+S,bytes.fromhex('303c00004e75'),pc(0x4efa,0x7f86,ss['block'])+b'\x4e\x71')
    put(0x7c5e+S,bytes.fromhex('4eb85f10'),pc(0x4eba,0x7c5e,ss['finish']))
    put(0x7c30+S,bytes.fromhex('4eba0218'),pc(0x4eba,0x7c30,ss['abort']))
    return bytes(s)
