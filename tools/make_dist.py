"배포 묶음 dist/YumemiMCD_KR_v0.9 + zip. 검증: 원본 → xdelta 적용 → md5 = 빌드 결과"
import sys,os,shutil,subprocess,hashlib,zipfile;sys.path.insert(0,'tools');sys.path.insert(1,'C:/claude/utils');import mdisc,build,readme_head
VER='v0.9';NAME='YumemiMCD_KR_'+VER;X=r'C:\claude\utils\xdelta.exe';D='dist/'+NAME;O=mdisc.P;n=os.path.basename(O);x=NAME+'.xdelta'
def md5(p):
    h=hashlib.md5()
    with open(p,'rb') as f:
        while b:=f.read(1<<22): h.update(b)
    return h.hexdigest().upper()
R='''몽견관 이야기 (메가 CD 일본판) 한글 패치 {v}
============================================================


[ 적용 방법 ]

  1) 갖고 계신 원본의 (Track 1).bin 을 이 폴더에 복사
  2) 한글패치_적용.bat 실행 → 이름 끝에 [KR] 이 붙은 파일이 만들어집니다
  3) 만든 파일 이름을 원본 트랙 1 이름으로 바꿔 넣고, 트랙 2번과 cue 는 그대로 쓰세요
     (파일 크기는 원본과 같습니다)

  직접 적용:
    xdelta.exe -d -s "원본 트랙 1" "패치 파일" "결과 파일"
  (Delta Patcher 같은 xdelta3 GUI 도구로 적용해도 됩니다. 원본이 다르면 xdelta 가 적용을 거부합니다.)


[ 바뀌는 것 ]

  - 원래 자막이 없던 모든 음성 대사에 한글 자막 (422줄)
  - 오프닝·메뉴·엔딩의 제목 그림
  - 백업 RAM 선택과 저장 관련 안내문


[ 알려진 점 ]

  - 자막이 나오는 동안 그림 아래쪽 8~24줄이 자막 자리로 가려집니다.
  - 대사는 음성을 듣고 옮긴 것이라 잘못 들은 곳이 있을 수 있습니다.
  - 원래 영어로 적힌 메뉴(NEW GAME·CONTINUE)와 스태프 롤은 원문 그대로입니다.
  - 이상한 곳이 있으면 알려 주세요.
'''
H=lambda m:readme_head.head([(2,n,1,md5(O),m)])   # 머릿글은 공용 양식
shutil.rmtree(D,ignore_errors=True);os.makedirs(D)
subprocess.run([X,'-e','-9','-f','-B','268435456','-s',O,build.OUT,f'{D}/{x}'],check=True);t='work/chk.bin';subprocess.run([X,'-d','-f','-B','268435456','-s',O,f'{D}/{x}',t],check=True);m=md5(t);os.remove(t);assert m==md5(build.OUT)
bat=f'''@echo off
chcp 949 >nul
if not exist "%~dp0{n}" (
  echo   [오류] 원본 트랙 1 파일을 이 폴더에 넣어 주세요 - readme 참고.
  pause & exit /b 1
)
"%~dp0xdelta.exe" -d -f -B 268435456 -s "%~dp0{n}" "%~dp0{x}" "%~dp0{n[:-4]} [KR].bin"
if errorlevel 1 (
  echo   [오류] 패치 실패 - 원본이 다를 수 있습니다 - readme 의 원본md5 확인.
  pause & exit /b 1
)
echo   완료: "{n[:-4]} [KR].bin"
pause
'''
for f,s in(('readme.txt',H(m)+R.format(v=VER)),('한글패치_적용.bat',bat)): open(f'{D}/{f}','wb').write(s.replace('\n','\r\n').encode('cp949'))
shutil.copy(X,D+'/xdelta.exe');z=f'dist/{NAME}.zip'
with zipfile.ZipFile(z,'w',zipfile.ZIP_DEFLATED) as q:
    for f in sorted(os.listdir(D)): q.write(f'{D}/{f}',f'{NAME}/{f}')
print('\n원본',md5(O),'패치',m,'zip',os.path.getsize(z),md5(z))
