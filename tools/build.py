# 트랙 1 빌드: 원본 사본 → MKG(자막·제목)·MEG(제목·안내문) 제자리 쓰기. --null = 무변경 왕복 검사
import sys,os,json,pickle,shutil,hashlib;sys.path.insert(0,'tools');import mdisc,subs,cdmode1,voice
from concurrent.futures import ProcessPoolExecutor
OUT='work/build/Yumemi Yakata no Monogatari (Japan) (Track 1).bin'
def files(d):
    S=subs.load();same=json.load(open('work/same.json'));AU=set(json.load(open('data/audio_only.json')));P={};n=0
    for p in ('work/title.pkl','work/notice.pkl'):
        for (f,s),x in pickle.load(open(p,'rb')).items(): P.setdefault(f,[]).append((s,x))
    B={}
    for f,rep in same.items():
        k=rep.split('/')[-1][:-4]
        if k in S: B[f],c=(voice.film if f in AU else subs.film)(d.get(f),S[k]); n+=c
    print('자막 넣은 파일',len(B),'장면',n,'합친 타일/장면',subs.compose.merge,subs.compose.mf); assert {k.split('/')[-1][:-4] for k in same}>=set(S)
    rev={}
    for f,r in same.items(): rev.setdefault(r,[]).append(f)
    for f,L in P.items():
        for g in rev.get(f,[f]):
            b=bytearray(B.get(g) or d.get(g))
            for s,x in L: b[s*2048:s*2048+20480]=x
            B[g]=bytes(b)
    return B
def work(L):
    f=open(mdisc.P,'rb');r=[]
    for l,x in L:
        f.seek(l*2352);s=bytearray(f.read(2352));assert s[15]==1
        if s[16:2064]!=x: s[16:2064]=x;r.append((l,bytes(cdmode1.fix(s))))
        elif '--null' in sys.argv:
            assert bytes(cdmode1.fix(bytearray(s)))==bytes(s),l
    return r
def main():
    d=mdisc.Disc();null='--null' in sys.argv;B={k:d.get(k) for k in list(d.files)[::4]} if null else files(d);J=[]
    for k,b in B.items():
        l,n=d.files[k];assert len(b)==n
        for i in range((n+2047)//2048):
            x=b[i*2048:i*2048+2048];J.append((l+i,x+d.sec(l+i)[len(x):]))
    if not null:
        s=voice.code(b''.join(d.sec(i) for i in range(16)));J+=[(i,s[i*2048:i*2048+2048]) for i in range(16)]
    J.sort();assert len({l for l,_ in J})==len(J)
    with ProcessPoolExecutor(12) as ex:R=[y for r in ex.map(work,[J[i:i+1500] for i in range(0,len(J),1500)]) for y in r]
    print('섹터',len(J),'바뀐',len(R))
    if null: assert not R;print('무변경 왕복 통과');return
    shutil.copyfile(mdisc.P,OUT)
    with open(OUT,'r+b') as f:
        for l,s in R: f.seek(l*2352);f.write(s)
    print('md5',hashlib.md5(open(OUT,'rb').read()).hexdigest().upper())
if __name__=='__main__': main()
