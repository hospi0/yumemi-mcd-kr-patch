# 세이브 안내문 26장 → work/notice.pkl
import sys,struct,pickle,numpy as np;sys.path.insert(0,'tools');import mdisc,frame
from PIL import Image,ImageDraw,ImageFont
Q=8;FT=ImageFont.truetype('C:/Windows/Fonts/NotoSerifKR-VF.ttf',14*Q);FT.set_variation_by_axes([700])
def draw(items):
    im=Image.new('L',(256*Q,144*Q));d=ImageDraw.Draw(im)
    for x,y,t in items:
        if t=='▶': d.polygon([(x*Q,(y+3)*Q),(x*Q,(y+15)*Q),((x+7)*Q,(y+9)*Q)],fill=255); continue
        w=FT.getlength(t)/Q
        if x is None: x=(256-w)/2
        assert x>=8 and x+w<=248,(t,w); d.text((round(x)*Q,(y-2)*Q),t,font=FT,fill=255)
    return np.asarray(im.resize((256,144),Image.BOX)).astype('f4')/255
IN='내장 백업 RAM';CA='백업 RAM 카트리지'
def C(y,*L): return [(None,y+i*19,t) for i,t in enumerate(L)]
def sel(k,vis):
    r=C(12,'사용할 백업 RAM을','선택해 주십시오.')
    for i,t in enumerate((IN,CA)):
        y=64+i*26
        if k==i: r.append((46,y,'▶'))
        if k!=i or vis: r.append((64,y,t))
    return r
def go(k,vis):
    r=[]
    for i,t in enumerate(('이대로 계속하기','컨트롤 화면으로 돌아가기')):
        y=52+i*22
        if k==i: r.append((34,y,'▶'))
        if k!=i or vis: r.append((52,y,t))
    return r
def lack(n): return [n+'의','빈 블록이 부족합니다.']
LI=C(8,*lack(IN))+C(52,'한 군데 저장하는 데 12블록이','필요합니다. 컨트롤 화면에서','필요 없는 파일을 지우거나','백업 RAM 카트리지를 써 주십시오.')
LC=C(18,*lack(CA))+C(62,'한 군데 저장하는 데 12블록이','필요합니다. 컨트롤 화면에서','필요 없는 파일을 지워 주십시오.')
def upto(n,k): return C(30,*lack(n))+C(76,k+' 군데까지 저장할 수 있습니다.')
D={'OPE/SMENU':[sel(0,1),sel(0,0),sel(1,1),sel(1,0)],
'SYS/SYS1':[C(52,IN+'에','저장하지 못했습니다.'),C(62,'데이터가 손상되었습니다.'),C(52,IN+'을','사용할 수 없습니다.'),C(52,IN+'을','초기화해 주십시오.'),LI],
'SYS/SYS2':[C(52,CA+'에','저장하지 못했습니다.'),C(62,'데이터가 손상되었습니다.'),C(52,CA+'를','사용할 수 없습니다.'),C(52,CA+'를','초기화해 주십시오.'),LC],
'SYS/SYS3':[LI,upto(IN,'한'),upto(IN,'두')],'SYS/SYS4':[LC,upto(CA,'한'),upto(CA,'두')],
'SYS/SYS5':[go(0,1),go(0,0),go(1,1),go(1,0)],'SYS/WRN':[C(52,'백업 RAM을','초기화해 주십시오.'),C(52,'백업 RAM의','용량이 부족합니다.')]}
def make(f,items,blue):
    f=bytearray(f); a=draw(items); k=np.rint(a*14).astype('u1')+1; T=k.reshape(18,8,32,8).transpose(0,2,1,3).reshape(-1,2)
    P=np.frombuffer(bytes(f[0x110:0x190]),'>u2').astype(int).copy()
    for i in range(15):
        v=round(i/14*7); P[1+i]=(7 if blue else v)<<9|v<<5|v<<1
    f[0x110:0x190]=P.astype('>u2').tobytes(); f[0x1d0:0x1d0+1152]=np.arange(1,577).astype('>u2').tobytes(); f[0x690+32:0x690+577*32]=(T[:,0]<<4|T[:,1]).tobytes(); return bytes(f)
d=mdisc.Disc();P={};I=[]
for n,L in D.items():
    b=d.get(n+'.MEG');r=frame.meg(b);assert len(r)==len(L)
    for (o,z),it in zip(r,L): P[(n+'.MEG',o)]=x=make(b[o*2048:o*2048+20480],it,n.endswith('WRN'));I.append(frame.rend(x)[40:184])
pickle.dump(P,open('work/notice.pkl','wb'));W=Image.new('RGB',(5*384,-(-len(I)//5)*218))
for j,a in enumerate(I): W.paste(Image.fromarray(a).resize((382,216)),(j%5*384,j//5*218))
W.save('work/t1.png')
