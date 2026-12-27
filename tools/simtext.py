# 두 CPU 흉내: 스테이트 메모리(문 앞 정지 장면) + 고친 코드로 자막 묶음을 실제로 주고받게 하고 VRAM·CRAM 을 그려 확인
import sys,json,pickle,struct,numpy as np;sys.path.insert(0,'tools');import voice,mdisc,mkg,subs
from unicorn import *;from unicorn.m68k_const import *
from PIL import Image
class VDP:
    def __init__(s,vram,cram): s.v=bytearray(vram);s.c=list(cram);s.p=None;s.a=0;s.cd=0;s.log=0
    def ctrl(s,x):
        if s.p is None and x>>14==2: raise Exception('레지스터 쓰기 %x'%x)
        if s.p is None: s.p=x;s.a=x&0x3fff;s.cd=x>>14
        else: s.a=s.p&0x3fff|(x&3)<<14;s.cd=s.p>>14|(x>>2&0x3c);s.p=None
    def data(s,x):
        s.p=None;s.log+=1
        if s.cd==1: s.v[s.a:s.a+2]=struct.pack('>H',x)
        elif s.cd==3: s.c[s.a//2&63]=x
        else: raise Exception('쓰기 모드 %x'%s.cd)
        s.a=s.a+2&0xffff
    def rd(s): assert s.cd==8;x=s.c[s.a//2&63];s.a+=2;return x
def draw(v,c,page):
    C=np.array([[(x>>1&7)*36,(x>>5&7)*36,(x>>9&7)*36] for x in c],'u1');T=np.frombuffer(bytes(v),'u1');T=np.stack([T>>4,T&15],1).reshape(-1,8,8);o=np.zeros((224,256,3),'u1')+C[0]
    for base in (0xe000,0xc000):
        m=np.frombuffer(bytes(v[base+page*0x800:base+page*0x800+0x800]),'>u2')
        for i in range(28*32):
            e=int(m[i]);t=T[e&0x7ff];t=t[:,::-1] if e&0x800 else t;t=t[::-1] if e&0x1000 else t;q=o[i//32*8:i//32*8+8,i%32*8:i%32*8+8];q[t>0]=C[(e>>13&3)*16+t][t>0]
    return o
class Sim:
    def __init__(s,tag,cram=None):
        s.com=bytearray(48);R=lambda e:open(f'work/states/{tag}.{e}','rb').read();d=mdisc.Disc();new=voice.code(b''.join(d.sec(i) for i in range(16)))
        prg=bytearray(R('prg'));wr=bytearray(R('wram'));o=b''.join(d.sec(i) for i in range(16))
        for i in range(32768):
            if new[i]!=o[i]:
                if i>=0x2000: assert prg[i+0x4000]==o[i];prg[i+0x4000]=new[i]
                elif i>=0x200: assert wr[i-0x200]==o[i];wr[i-0x200]=new[i]
        C=pickle.load(open('work/states/nosub.pkl','rb')) if tag=='no' else None
        s.vdp=VDP(R('vram'),cram or np.frombuffer(C[5],'<u2').tolist());s.page=0 if wr[0x1335]==0 else 1
        s.main=Uc(UC_ARCH_M68K,UC_MODE_BIG_ENDIAN);s.sub=Uc(UC_ARCH_M68K,UC_MODE_BIG_ENDIAN);M,S=s.main,s.sub
        for u in(M,S): u.ctl_set_cpu_model(UC_CPU_M68K_M68000)
        M.mem_map(0xff0000,0x10000);M.mem_write(0xff0000,bytes(wr));M.mem_map(0x200000,0x40000)
        S.mem_map(0,0x80000);S.mem_write(0,bytes(prg));S.mem_map(0xc0000,0x20000)
        def rd(u,off,n,_b): return int.from_bytes(s.com[off:off+n],'big')
        def wm(u,off,n,v,_b):
            assert off<0x20 or n==0 or off>=0x10 and off<0x20,('메인이 서브 칸에 씀',hex(off));s.com[off:off+n]=v.to_bytes(n,'big')
        M.mmio_map(0xa12000,0x1000,lambda u,o,n,b:int.from_bytes(s.com[o:o+n],'big') if o<48 else 0,None,lambda u,o,n,v,b:s.com.__setitem__(slice(o,o+n),(v&(1<<8*n)-1).to_bytes(n,'big')),None)
        def vr(u,o,n,b): return s.vdp.rd() if o<4 else 0
        def vw(u,o,n,v,b):
            f=s.vdp.data if o<4 else s.vdp.ctrl
            if n==4: f(v>>16&0xffff);f(v&0xffff)
            else: f(v&0xffff)
        M.mmio_map(0xc00000,0x1000,vr,None,vw,None)
        S.mmio_map(0xff8000,0x1000,lambda u,o,n,b:int.from_bytes(s.com[o:o+n],'big') if o<48 else 0,None,lambda u,o,n,v,b:s.com.__setitem__(slice(o,o+n),(v&(1<<8*n)-1).to_bytes(n,'big')),None)
        M.reg_write(UC_M68K_REG_A5,0xc00004);M.reg_write(UC_M68K_REG_A6,0xc00000);M.reg_write(UC_M68K_REG_A7,0xfffd00);s.mpc=0xff083e;s.mi=0
        s.com[0x20:0x2c]=bytes(range(1,13));s.runm(3000)
    def runm(s,n): s.main.emu_start(s.mpc,0,count=n);s.mpc=s.main.reg_read(UC_M68K_REG_PC);s.mi+=n
    def call(s,pc,stop=0x7fff0,patch=()):
        "서브 루틴 하나를 메인과 번갈아 돌림 → 서브 명령 수"
        S=s.sub;S.reg_write(UC_M68K_REG_A7,0x5e00);S.mem_write(0x5e00,struct.pack('>I',stop));regs=[UC_M68K_REG_D0+i for i in range(8)]+[UC_M68K_REG_A0+i for i in range(7)]
        for i,r in enumerate(regs): S.reg_write(r,0x1111*(i+1))
        s0=s.mi;n=0
        while pc!=stop:
            S.emu_start(pc,stop,count=20);pc=S.reg_read(UC_M68K_REG_PC);s.runm(20);n+=20;assert n<3e6,hex(pc)
        assert S.reg_read(UC_M68K_REG_A7)==0x5e04;bad=[i for i,r in enumerate(regs) if S.reg_read(r)!=0x1111*(i+1)];assert s.com[0x20:0x2c]==bytes(range(1,13));return s.mi-s0,bad,S.reg_read(UC_M68K_REG_D0)
    def block(s,payload,disp=0): s.sub.mem_write(0xc0800,payload[:20480]);s.sub.mem_write(0x7fa6,struct.pack('>H',disp));return s.call(0x7f86)
    def end(s): s.sub.mem_write(0x5f10,b'\x4e\x75');return s.call(voice.asm68.assemble(open('asm/sub.s',encoding='utf8').read(),0x96b0)[1]['finish'])
if __name__=='__main__':
    d=mdisc.Disc();L=subs.load()['HAL_SV80'];b=d.get('HAL/HAL_SV80.MKG');nb,_=voice.film(b,L);st,_=mkg.scan(b);ims=[]
    for tag,cram in(('no',None),('3',None)):
        if tag=='3': cram=x.vdp.c[:]
        x=Sim(tag,cram);v0=bytes(x.vdp.v);c0=x.vdp.c[:];mx=0
        r=x.block(nb[st[0]*2048:][:20480],1);assert bytes(x.vdp.v)==v0;print(tag,'화면 표시 재생일 때는 아무 일도 안 함',r)
        for k,j in enumerate(voice.plan(st,L)):
            r=x.block(nb[st[2*k]*2048:][:20480]);assert r[2]==0 and r[1]==[0],r;mx=max(mx,r[0]);im=draw(x.vdp.v,x.vdp.c,x.page);bm=voice.bitmap(L[j][2]) if j is not None else np.zeros((32,256))
            z=im[184:216];assert ((z.min(2)>200)==(bm>0)).all(),(k,j);assert (im[:184]==draw(v0,c0,x.page)[:184]).all()
            if k in(0,4,13): ims.append(im)
        x.end();assert x.vdp.c==c0;w=draw(x.vdp.v,x.vdp.c,x.page);assert (w==draw(v0,c0,x.page)).all();print(tag,'쪽',x.page,'한 번 보내는 데 메인 명령 최대',mx,'· 끝난 뒤 화면·색 원래대로')
    W=Image.new('RGB',(3*264,2*232),(70,0,70))
    for i,m in enumerate(ims): W.paste(Image.fromarray(m),(i%3*264,i//3*232))
    import os;os.makedirs('미리보기',exist_ok=True);W.resize((W.width*2,W.height*2),0).save('미리보기/문앞_음성자막.png')
