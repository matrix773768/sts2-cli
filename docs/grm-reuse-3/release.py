"""One-time publication under the project workspace. Existing data may not be replaced."""
from base import *
import re,zipfile,xml.etree.ElementTree as ET
import offline
REL='docs/grm-reuse-3/'
DEST=R/REL
STAGE=R/'docs/.grm-reuse-3.partial'
ZROOT=D.parent/'release'
ZIP=ZROOT/'GRM-REUSE-3-light.zip'
COVER={'MANIFEST.json','SEAL.json'}
def fixed():
 assert X.name=='GRM-REUSE-3'and not ARC
 assert all(p.resolve()==p for p in [W,R,X,D,ZROOT,DEST,STAGE,ZIP])
 assert STAGE.parent==DEST.parent==R/'docs' and D.parent==ZROOT.parent==E/'grm-reuse-3'
 assert git('branch','--show-current')==js('baseline.json')['protection']['branch'] and git('rev-parse','HEAD')==HEAD
 assert git('diff','--name-only')==''
 return safety()
def inventory(root,local=False):
 items={}
 for p in sorted(root.rglob('*')):
  k=p.relative_to(root).as_posix()
  if root==X and k.startswith('tmp/'):continue
  assert p.resolve()==p
  if p.is_dir()or (local and k in COVER):continue
  assert p.is_file() and not k.endswith(('.exe','.partial','.lock','.pyc','.pkl','.log'))
  if p.suffix=='.pt':assert root==D and k.startswith(('adapt/','pre/'))
  if p.suffix=='.dll':assert root==D and k=='native/engine.dll'
  items[k]=[p.stat().st_size,fh(p)]
 return items
def totals(y):return sum(v[0]for v in y.values())
def pids(numbers):
 proc=(ctypes.c_ulong*16384)();length=ctypes.c_ulong(0)
 assert ctypes.windll.psapi.EnumProcesses(proc,ctypes.sizeof(proc),ctypes.byref(length)) and length.value<ctypes.sizeof(proc)
 return sorted(set(proc[:length.value//ctypes.sizeof(ctypes.c_ulong)])&numbers)
def logs():
 records=list(map(json.loads,Path('events.jsonl').read_bytes().splitlines()))
 start={(a['job'],a['start']['pid']):a['start']for a in records if 'start'in a}
 ends={(a['job'],a['end']['pid']):a for a in records if 'end'in a}
 assert len(start)==len(ends)==len(records)//2 and start.keys()==ends.keys()
 progress=[json.loads(v)for v in Path('progress.jsonl').read_bytes().splitlines()]
 last={v['tag']:v for v in progress}
 assert all(v['count']==v['n']for v in last.values()),[(k,v)for k,v in last.items()if v['count']!=v['n']]
 assert sum(v['count']for k,v in last.items()if k.startswith('CPU-main-cold-'))==codecheck('plan')['ne']
 failures=[v['job']for v in ends.values()if v['issue']]
 assert failures==js('resolution.json')['failed_stages'],failures
 active=pids({i[1]for i in ends})
 reused=[]
 for pid in active:
  last=max(datetime.datetime.fromisoformat(r['end']['at']).timestamp() for k,r in ends.items() if k[1]==pid)
  api=ctypes.windll.kernel32;api.OpenProcess.restype=ctypes.c_void_p
  handle=api.OpenProcess(0x1000,False,pid)
  if handle:
   times=[ctypes.c_ulonglong()for _ in range(4)]
   try:
    assert api.GetProcessTimes(ctypes.c_void_p(handle),*(ctypes.byref(x)for x in times))
    assert times[0].value/1e7-11644473600>last+1,('live worker',pid)
    reused.append(pid)
   finally:api.CloseHandle(ctypes.c_void_p(handle))
  else:assert not pids({pid}),('unchecked PID',pid)
 samples=[js('baseline.json')['health'],*start.values()]+[a['end'] for a in ends.values()]+[a['health']for a in progress]+[a['health']for a in log('measure')]+[safety()]
 assert all(x['ac']==1 and x['disk']>112e9 for x in samples)
 return dict(reused=reused,jobs=len(ends),stopped=len(ends),pids=sorted({i[1]for i in ends}),errors=failures,points=len(samples),disk_min=min(x['disk']for x in samples),peak_rss=max(x['peak']for x in samples),ram_min=min(x['ram']for x in samples),sum_wall=sum(x['seconds']for x in ends.values()),cpu=sum(x['cpu']for x in ends.values()))
def validate_files():
 for p in X.glob('*.md'):
  s=p.read_text('utf-8')
  for match in re.findall(r'\]\(([^)]+)\)',s):
   k=match.split('#')[0]
   assert (X/k).is_file() or k in COVER or (not (X/'resources.json').exists()and k in ('RESOURCES.md','resources.json','EXTERNAL.json.gz','verification.json')),(p,k)
  width=0
  for line in s.splitlines():
   assert line.rstrip()==line,(p,line)
   if line.startswith('|'):
    size=line.count('|')
    if width:assert size==width,(p,line)
    width=size
   else:width=0
 for path in X.glob('*.py'):compile(path.read_bytes(),str(path),'exec')
 assert len(list((X/'figures').glob('*.svg')))==6
 for f in (X/'figures').glob('*.svg'):
  root=ET.parse(f).getroot();count=0
  for obj in root.iter():
   if obj.tag.endswith('text'):
    assert 0<=float(obj.get('x'))<float(root.get('width'))and 0<=float(obj.get('y'))<float(root.get('height'))
   if obj.tag.endswith('circle'):count+=1
  assert count=={'learning':36,'course':48,'target':32,'transfer':24,'observations':36,'modes':54}[f.stem],(f,count)
def check():
 fixed();assert protected()==js('baseline.json')['protection']
 assert not DEST.exists()and not STAGE.exists()
 validate_files()
 import audit_release
 info=audit_release.check()
 print('ready',logs()['jobs'],now(),len(inventory(X,True)))
 return info
def finalize():
 assert not Path('SEAL.json').exists()
 audit=check()
 put('verification.json',audit)
 external=inventory(D)
 put('EXTERNAL.json.gz',external)
 offline.assets(D)
 tmpbytes=sum(p.stat().st_size for p in TMP.rglob('*')if p.is_file())
 info=logs()
 duration=elapsed();environment=safety()
 proof=dict(t0=START.isoformat(),at=now(),seconds=duration,external_files=len(external),external_bytes=totals(external),cache_logical_bytes=tmpbytes,audit=info,last=environment,protection=protected(),release='local only')
 assert proof['protection']==js('baseline.json')['protection']
 put('resources.json',proof)
 put('RESOURCES.md',f"""# 资源与回收

[主报告](REPORT.md) · [成本](COST.md) · [机器回执](resources.json) · [阶段日志](events.jsonl) · [吞吐、估时与断点](progress.jsonl) · [复核](verification.json)

|项目|记录|
|---|---:|
|开始|{START.isoformat(timespec='seconds')}|
|打包前核验|{proof['at']}|
|到此墙钟|{duration/60:.2f} 分钟|
|记录内 CPU 合计|{info['cpu']/60:.2f} 分钟|
|各阶段耗时之和，含并发|{info['sum_wall']/60:.2f} 分钟|
|单进程采样峰值工作集|{info['peak_rss']/1e6:.1f} MB|
|健康采样数|{info['points']}|
|最低可用内存|{info['ram_min']/1e9:.2f} GB|
|最低可用磁盘|{info['disk_min']/1e9:.2f} GB|
|打包前可用磁盘|{environment['disk']/1e9:.2f} GB|
|外置实验文件|{len(external):,} 个，{totals(external):,} 字节|
|本轮隔离工作缓存|{tmpbytes:,} 字节|

采用十进制 GB，按逻辑字节计，未含文件系统开销、工作副本、Git 和轻量包。CPU 合计只涵盖阶段日志中的进程，不含编辑、命令行启动、子进程和打包本身。数学库限制单线程，CPU 阶段间有并发，GPU 独立训练与推理。显存及各臂耗时见成本页。所有记录点为交流供电，内部停发余量 112 GB，项目要求 100 GB。

共 {info['jobs']} 个有起止记录的阶段，回收时已逐个核对工作进程退出。共 {len(info['errors'])} 项记录了异常，均见[处理说明](resolution.json)。所有正式冷载和独立复核完成。先前实验冻结凭据未变，配置和 BV9 三项凭据与开工一致。无游戏战斗、清理、晋级、推送或后续任务。外置索引及恢复路径见 [说明](REPRODUCE.md)。
""")
 validate_files()
 local=inventory(X,True)
 put('MANIFEST.json',dict(local=local,external=fh('EXTERNAL.json.gz'),branch=proof['protection']['branch'],head=HEAD))
 put('SEAL.json',dict(at=now(),manifest=fh('MANIFEST.json'),local_count=len(local),local_bytes=totals(local),external_files=len(external),external_bytes=totals(external),verification=fh('verification.json'),research_only=True))
 offline.verify()
 print(proof['at'],info['cpu'],duration,info['disk_min'],totals(external))
def members():return sorted([*js('MANIFEST.json')['local'],*COVER])
def mirror(target):
 assert target in [STAGE,DEST]and target.resolve()==target
 assert inventory(target)=={k:[(X/k).stat().st_size,fh(X/k)]for k in members()}
def test_zip(p):
 with zipfile.ZipFile(p)as z:
  assert z.testzip()==None and z.namelist()==members()
  assert all(z.read(k)==(X/k).read_bytes() for k in members())
 return fh(p)
def publish():
 fixed();offline.verify()
 assert protected()==js('baseline.json')['protection'] and not DEST.exists()and not STAGE.exists()
 ZROOT.mkdir(exist_ok=True)
 tmp=ZIP.with_suffix('.partial')
 if not ZIP.exists():
  with zipfile.ZipFile(tmp,'x',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
   for k in members():z.write(X/k,k)
  test_zip(tmp);tmp.rename(ZIP)
 h=test_zip(ZIP)
 side=Path(str(ZIP)+'.sha256')
 if not side.exists():
  with side.open('x',encoding='ascii')as s:s.write(h+'  '+ZIP.name+'\n')
 assert side.read_text().split()[0]==h
 fixed();STAGE.mkdir()
 for k in members():
  p=STAGE/k;assert p.resolve()==p and STAGE in p.parents
  p.parent.mkdir(parents=True,exist_ok=True)
  with p.open('xb')as out:out.write((X/k).read_bytes())
 mirror(STAGE)
 assert not DEST.exists()and STAGE.parent==DEST.parent and STAGE.resolve()==STAGE
 STAGE.rename(DEST);mirror(DEST)
 print('published',len(members()),ZIP.stat().st_size,h,now())
def staged():
 fixed();offline.verify();mirror(DEST)
 base=js('baseline.json')['protection'];snap=protected()
 assert snap['head']==base['head'] and snap['files']==base['files']
 assert sorted(s for s in snap['dirty'].splitlines() if s.startswith('??'))==sorted(base['dirty'].splitlines())
 assert git('diff','--cached','--name-only','-z').rstrip('\0').split('\0')==sorted(REL+k for k in members())
 algo=git('rev-parse','--show-object-format')
 items=git('ls-files','--stage','-z','--',REL).rstrip('\0').split('\0')
 for line in items:
  meta,name=line.split('\t',1);mode,h,num=meta.split()
  assert mode=='100644'and name.startswith(REL) and num=='0'
  a=(R/name).read_bytes()
  assert hashlib.new(algo,b'blob '+str(len(a)).encode()+b'\0'+a).hexdigest()==h,name
 assert len(items)==len(members())and git('diff','--cached','--check')==''
 assert test_zip(ZIP)==Path(str(ZIP)+'.sha256').read_text().split()[0]
 print('staged',len(items),'accounted',logs()['stopped'],safety(),round((time.time()-START.timestamp())/60,3))
if __name__=='__main__':{'check':check,'seal':finalize,'publish':publish,'staged':staged}[sys.argv[1]]()
