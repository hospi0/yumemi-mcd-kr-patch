import json
D=json.load(open('work/asr.json',encoding='utf-8'));o=open('work/asr_view.txt','w',encoding='utf-8')
for k in sorted(D):
    r=D[k];f=lambda x:' '.join(f"[{s['s']:.1f}-{s['e']:.1f}]{s['t']}" for s in r[x]);g=lambda x:' '.join(s['t'] for s in r[x]);p=min([s['p'] for s in r['voc']] or [0])
    v,q,h=g('voc'),g('org'),g('hint');o.write(f"#{k} {r['len']:.0f} V{'!%.1f'%p if p<-.6 else ''}{f('voc')}\n"+(f" O {q}\n" if q.replace(' ','')!=v.replace(' ','') else '')+(f" H {h}\n" if h.replace(' ','') not in(v.replace(' ',''),q.replace(' ','')) else ''))
o.close()
