# 작은 68000 어셈블러(필요한 명령만, GNU 표기) + capstone 되풀기 확인
import re,struct
SZ={'b':0,'w':1,'l':2};CC={'bra':0,'bsr':1,'bcc':4,'bcs':5,'bne':6,'beq':7,'bpl':10,'bmi':11}
def split(s):
    r=[];d=0;c=''
    for ch in s:
        if ch=='(':d+=1
        if ch==')':d-=1
        if ch==',' and d==0:r.append(c.strip());c=''
        else:c+=ch
    return r+[c.strip()] if c.strip() else r
def assemble(src,org):
    L=[]
    for l in src.split('\n'):
        l=l.split('|')[0].strip()
        while m:=re.match(r'(\w+):\s*',l): L.append((m[1],None));l=l[m.end():]
        if l and not l.startswith('.text'): L.append((None,l))
    sym={}
    for ps in range(3):
        pc=org;out=b'';seen=[]
        def val(e):
            e=e.strip()
            if m:=re.fullmatch(r'(\d)([bf])',e):
                k=[a for a,n in P if n==m[1]] if ps else [pc];c=[a for a in k if (a<=pc0 if m[2]=='b' else a>pc0)];return (c[-1] if m[2]=='b' else c[0]) if c else pc0
            v=0
            for t in e.split('+'):
                t=t.strip();v+=int(t,0) if re.match(r'-?\d',t) else sym.get(t,org)
            return v
        def reg(e):
            m=re.fullmatch(r'%(d|a)(\d)|%(sp)',e);return None if not m else (1,7) if m[3] else (0 if m[1]=='d' else 1,int(m[2]))
        def ea(e,sz,at):
            "→ (방식,번호,뒤붙임)"
            r=reg(e)
            if r: return r[0],r[1],b''
            if e[0]=='#':
                v=val(e[1:]);return 7,4,struct.pack('>I',v&0xffffffff) if sz==2 else struct.pack('>H',v&0xffff if sz else v&255)
            if m:=re.fullmatch(r'\((%\w+)\)\+',e): return 3,reg(m[1])[1],b''
            if m:=re.fullmatch(r'-\((%\w+)\)',e): return 4,reg(m[1])[1],b''
            if m:=re.fullmatch(r'\((%\w+)\)',e): return 2,reg(m[1])[1],b''
            if m:=re.fullmatch(r'(\w+)\(%pc\)',e): return 7,2,struct.pack('>h',val(m[1])-at)
            if m:=re.fullmatch(r'(-?\w+)\((%\w+)\)',e): return 5,reg(m[2])[1],struct.pack('>h',val(m[1]))
            if e.endswith('.w'): return 7,0,struct.pack('>H',val(e[:-2]))
            return 7,1,struct.pack('>I',val(e))
        def rl(s):
            m=0
            for p in s.split('/'):
                a,_,b=p.partition('-');a=reg(a);b=reg(b) if b else a
                for i in range(a[1],b[1]+1): m|=1<<(i+8*a[0])
            return m
        N=[]
        for lab,l in L:
            pc0=pc
            if lab:
                if lab.isdigit(): N.append((pc,lab))
                else: sym[lab]=pc
                continue
            op,_,a=l.partition(' ');A=split(a);op,_,s=op.partition('.');z=SZ.get(s,1);H=lambda *w:b''.join(struct.pack('>H',x&0xffff) for x in w)
            if op=='' : c=b''.join(struct.pack('>H',val(x)&0xffff) for x in A)   # .word
            elif op in CC:
                d=val(A[0])-(pc+2);w=0x6000|CC[op]<<8
                if s=='s': assert ps<2 or (-128<=d<=127 and d),(l,d);c=H(w|d&255)
                else: c=H(w,d)
            elif op=='dbra': c=H(0x51c8|reg(A[0])[1],val(A[1])-(pc+2))
            elif op=='rts': c=H(0x4e75)
            elif op=='moveq': c=H(0x7000|reg(A[1])[1]<<9|int(A[0][1:],0)&255)
            elif op=='movem':
                if A[0][0]=='%': m=rl(A[0]);c=H(0x48e7&0xffb8|z-1<<6|4<<3|7,int(f'{m:016b}'[::-1],2))
                else: c=H(0x4c98&0xffb8|z-1<<6|3<<3|7,rl(A[1]))
            elif op in('tst','clr'): m,r,x=ea(A[0],z,pc+2);c=H({'tst':0x4a00,'clr':0x4200}[op]|z<<6|m<<3|r)+x
            elif op=='lea': m,r,x=ea(A[0],2,pc+2);c=H(0x41c0|reg(A[1])[1]<<9|m<<3|r)+x
            elif op in('jmp','jsr'): m,r,x=ea(A[0],2,pc+2);c=H({'jmp':0x4ec0,'jsr':0x4e80}[op]|m<<3|r)+x
            elif op in('cmp','and','or') and A[0][0]=='#':
                _,_,i=ea(A[0],z,0);m,r,x=ea(A[1],z,0);c=H({'cmp':0xc00,'and':0x200,'or':0}[op]|z<<6|m<<3|r)+i+x
            elif op=='move':
                m,r,x=ea(A[0],z,pc+2);M,R,X=ea(A[1],z,0);c=H({0:1,1:3,2:2}[z]<<12|R<<9|M<<6|m<<3|r)+x+X
            elif op in('addq','subq'): m,r,x=ea(A[1],z,0);c=H(0x5000|(int(A[0][1:])&7)<<9|(op=='subq')<<8|z<<6|m<<3|r)+x
            elif op=='lsl': c=H(0xe108|(int(A[0][1:])&7)<<9|z<<6|reg(A[1])[1])
            elif op=='swap': c=H(0x4840|reg(A[0])[1])
            elif op=='add': m,r,x=ea(A[0],z,0);c=H(0xd000|reg(A[1])[1]<<9|z<<6|m<<3|r)+x
            else: raise ValueError(l)
            out+=c;pc+=len(c)
        P=N
    return out,sym
def show(b,org):
    from capstone import Cs,CS_ARCH_M68K,CS_MODE_BIG_ENDIAN,CS_MODE_M68K_000
    m=Cs(CS_ARCH_M68K,CS_MODE_BIG_ENDIAN|CS_MODE_M68K_000);o=0
    while o<len(b):
        i=next(m.disasm(b[o:o+12],org+o),None)
        if i: print('%06x %-20s %s %s'%(i.address,b[o:o+i.size].hex(),i.mnemonic,i.op_str));o+=i.size
        else: print('%06x .word %s'%(org+o,b[o:o+2].hex()));o+=2
if __name__=='__main__':
    for f,o,lim in(('sub',0x96b0,0x9792),('main',0xff0156,0xff0584)):
        b,s=assemble(open(f'asm/{f}.s',encoding='utf8').read(),o);print('==',f,len(b),'한도',lim-o,{k:hex(v) for k,v in s.items()});assert len(b)<=lim-o;show(b,o)
