"원음 → demucs 목소리만 → work/voc/*.npy(16kHz). demucs-venv 로 실행"
import glob,os,subprocess,numpy as np,torch
from demucs.pretrained import get_model
from demucs.apply import apply_model
import torch.nn.functional as F
FF='C:/claude/utils/ffmpeg-9.0.1-essentials_build/bin/ffmpeg.exe';m=get_model('htdemucs').cuda().eval();vi=m.sources.index('vocals')
for p in sorted(glob.glob('work/wav/*.wav')):
    k=os.path.basename(p)[:-4];o=f'work/voc/{k}.npy'
    if os.path.exists(o): continue
    a=np.frombuffer(subprocess.run([FF,'-v','error','-i',p,'-ar','44100','-f','f32le','-'],capture_output=True).stdout,'<f4').reshape(-1,2).T.copy();t=torch.from_numpy(a);n=t.shape[1];s=t.std()+1e-6;t=F.pad(t/s,(0,max(0,44100-n)))
    with torch.no_grad(): y=apply_model(m,t[None].cuda(),shifts=1,overlap=.25)[0,vi].mean(0)[:n]*s
    r=subprocess.run([FF,'-v','error','-f','f32le','-ar','44100','-ac','1','-i','-','-ar','16000','-f','f32le','-'],input=y.cpu().numpy().astype('<f4').tobytes(),capture_output=True).stdout;np.save(o,np.frombuffer(r,'<f4'))
print('끝')
