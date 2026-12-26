# 메가 CD 원본 디스크(MODE1/2352) 읽기 전용
import struct
P='C:/claude/project/yumemi-mcd-kr-patch/work/orig/Yumemi Yakata no Monogatari (Japan) (Track 1).bin'   # F: 원본 사본
class Disc:
    def __init__(s,p=P):
        s.f=open(p,'rb');s.files={};r=s.sec(16)[156:190];s.walk(struct.unpack('<I',r[2:6])[0],struct.unpack('<I',r[10:14])[0],'')
    def sec(s,l): s.f.seek(l*2352+16);return s.f.read(2048)
    def rd(s,l,n):
        c=(n+2047)//2048;s.f.seek(l*2352);b=s.f.read(c*2352);return b''.join(b[i*2352+16:i*2352+2064] for i in range(c))[:n]
    def walk(s,l,n,p):
        d=s.rd(l,n)
        for o in range(0,n,2048):
            while o<n and d[o]:
                e=d[o:o+d[o]];L,=struct.unpack('<I',e[2:6]);z,=struct.unpack('<I',e[10:14]);nm=e[33:33+e[32]]
                if nm not in(b'\0',b'\1'):
                    nm=p+nm.decode().split(';')[0]
                    if e[25]&2: s.walk(L,z,nm+'/')
                    else: s.files[nm]=(L,z)
                o+=d[o]
    def get(s,n): return s.rd(*s.files[n])
