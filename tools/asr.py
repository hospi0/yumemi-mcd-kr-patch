"분리 음성·원음·힌트 세 벌 받아쓰기, 낱말 시각 포함 → work/asr.json. whisper-venv 로 실행"
import json,glob,os,subprocess,numpy as np
from faster_whisper import WhisperModel
FF='C:/claude/utils/ffmpeg-9.0.1-essentials_build/bin/ffmpeg.exe';m=WhisperModel('large-v3',device='cuda',compute_type='float16');D=json.load(open('work/asr.json',encoding='utf-8')) if os.path.exists('work/asr.json') else {};P='夢見館の物語。蝶になった妹、館の住人、長老、満月の夜、魔力。'
for p in sorted(glob.glob('work/voc/*.npy')):
    k=os.path.basename(p)[:-4]
    if k in D: continue
    r={};a=np.frombuffer(subprocess.run([FF,'-v','error','-i',f'work/wav/{k}.wav','-ac','1','-ar','16000','-f','f32le','-'],capture_output=True).stdout,'<f4').copy()
    for n,x,pr in(('voc',np.load(p).copy(),None),('org',a,None),('hint',a,P)):
        r[n]=[dict(s=round(s.start,2),e=round(s.end,2),t=s.text.strip(),p=round(s.avg_logprob,2),n=round(s.no_speech_prob,2),w=[(round(q.start,2),round(q.end,2),q.word) for q in s.words or []]) for s in m.transcribe(x,language='ja',beam_size=5,condition_on_previous_text=False,word_timestamps=True,initial_prompt=pr)[0]]
    r['len']=round(len(a)/16000,2);D[k]=r
json.dump(D,open('work/asr.json','w',encoding='utf-8'),ensure_ascii=False);print('끝',len(D))
