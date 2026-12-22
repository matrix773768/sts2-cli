"""One-time publication under the project workspace. Existing data may not be replaced."""
from local import *
import re,zipfile,xml.etree.ElementTree as ET
import offline
REL='docs/grm-bind-1/'
DEST=R/REL
STAGE=R/'docs/.grm-bind-1.partial'
ZROOT=D.parent/'release'
ZIP=ZROOT/'GRM-BIND-1-light.zip'
COVER={'MANIFEST.json','SEAL.json'}
def fixed():
 assert X.name=='GRM-BIND-1'and not ARCHIVE
 assert all(p.resolve()==p for p in [W,R,X,D,ZROOT,DEST,STAGE,ZIP])
 assert STAGE.parent==DEST.parent==R/'docs' and D.parent==ZROOT.parent==E/'grm-bind-1'
 assert git('branch','--show-current')==js('base.json')['branch'] and git('rev-parse','HEAD')==HEAD
 assert git('diff','--name-only')==''
 return safety()
def inventory(root,local=False):
 files={}
 for p in sorted(root.rglob('*')):
  assert p.resolve()==p
  if p.is_dir():continue
  k=p.relative_to(root).as_posix()
  if local and k in COVER:continue
  if root==X and k.startswith('tmp/'):
   assert p.suffix=='.lock'and p.stat().st_size==0
   continue
  assert p.is_file()and not k.endswith(('.exe','.dll','.pt','.partial','.lock','.pyc','.pkl','.log'))
  files[k]=[p.stat().st_size,fh(p)]
 return files
def totals(items):return sum(v[0]for v in items.values())
def logs():
 records=list(map(json.loads,Path('events.jsonl').read_bytes().splitlines()))
 start={(a['job'],a['start']['pid']):a['start'] for a in records if 'start'in a}
 ends={(a['job'],a['end']['pid']):a for a in records if 'end'in a}
 # Concurrent Windows append lost a start line. Never fabricate a start sample.
 missing=ends.keys()-start.keys()
 assert not start.keys()-ends.keys() and missing=={('dispatch-cold',17312)}
 assert len(start)+len(ends)==len(records)
 independent=[v for k,v in ends.items()if k[0]=='dispatch-cold' and k in start]
 assert len(independent)==1 and not independent[0]['issue']
 for ix,pid in enumerate((17312,independent[0]['end']['pid'])):
  history=[r['done']for r in map(json.loads,Path('progress.jsonl').read_bytes().splitlines())if r['key']=='recall'and r['status']['pid']==pid]
  assert history==[40,80,120,160,179]and not ends['dispatch-cold',pid]['issue']
 # A short-lived shell can reuse an exited worker's numeric PID.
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
 assert sorted(a[0] for a,b in ends.items() if b['issue'])==['propose','trace-diagnostics']
 for f in X.glob('*.state.json'):
  d=js(f);assert d['done']==d['total'] and d['eta_s']==0
 samples=[js('base.json')['health'],*start.values()]+[a['end']for a in ends.values()]+[a['status'] for a in map(json.loads,Path('progress.jsonl').read_bytes().splitlines())]+[safety()]
 assert all(x['ac']==1 and x['disk']>112e9 for x in samples)
 return dict(reused=reused,jobs=len(ends),stopped=len(ends),pids=sorted(i[1]for i in ends),missing_start=sorted(missing),isolated_repeat=independent[0],errors=2,points=len(samples),disk_min=min(x['disk']for x in samples),peak_rss=max(x['peak']for x in samples),ram_min=min(x['ram']for x in samples),sum_wall=sum(x['seconds']for x in ends.values()),cpu=sum(x['cpu']for x in ends.values()))
def pids(numbers):
 proc=(ctypes.c_ulong*16384)();length=ctypes.c_ulong(0)
 assert ctypes.windll.psapi.EnumProcesses(proc,ctypes.sizeof(proc),ctypes.byref(length)) and length.value<ctypes.sizeof(proc)
 return sorted(set(proc[:length.value//ctypes.sizeof(ctypes.c_ulong)])&numbers)
def validate_files():
 for p in X.glob('*.md'):
  s=p.read_text('utf-8')
  for match in re.findall(r'\]\(([^)]+)\)',s):
   k=match.split('#')[0]
   if k.startswith('../'):assert (DEST/k).resolve().parent in (S,SD,SR) and (R/'docs'/k[3:]).exists(),k
   else:assert (X/k).is_file() or k in COVER or (k in ('RESOURCES.md','EXTERNAL.json.gz') and not (X/'resources.json').exists()),k
  width=0
  for line in s.splitlines():
   assert line.rstrip()==line,(p,line)
   if line.startswith('|'):
    size=line.count('|')
    if width:assert size==width,(p,line)
    width=size
   else:width=0
 for path in X.glob('*.py'):compile(path.read_bytes(),str(path),'exec')
 for f in (X/'figures').glob('*.svg'):
  root=ET.parse(f).getroot()
  count=0
  for obj in root.iter():
   if obj.tag.endswith('text'):
    assert 0<=float(obj.get('x'))<float(root.get('width'))and 0<=float(obj.get('y'))<float(root.get('height'))
   if obj.tag.endswith('circle'):count+=1
  assert count=={'neural':116,'symbol':270,'primary':84}[f.stem],(f,count)
 for k,n in [(i,['DH','DV','B0','BF','BC','BS','T'])for i in ('retro','curves','budgets')]:
  assert set(a['arm'] for a in readtab(k))==set(n)
 lines=Path('REPORT.md').read_text('utf8').splitlines()
 def cells(prefix):return [s.strip() for s in next(i for i in lines if i.startswith(prefix)).split('|')[2:-1]]
 for level in range(1,6):
  for m,v in zip(NN+SYM,cells('| L'+str(level)+' '),strict=True):
   d={r['moment']:r['hit']for r in readtab('retro')if r['arm']==m and r['course']==str(level)}
   assert '/'.join([d['pre'],d['end'],d['post']])==v
 for m in NN+SYM:
  z=cells('| '+m+' |')
  assert z[:5]==[r['hit']for r in readtab('curves')if r['arm']==m]
  assert z[-1]==next(t['n']for t in readtab('patterns')if t['arm']==m and t['pattern']=='11111')
 assert len(readtab('bindings'))==7*6*5
 for r in readtab('first-demo'):
  assert any(x['seed']==r['seed']and x['level']==r['level']and x['g']==r['g']and x['n']==r['dose']for x in readtab('first'))
def check():
 fixed();assert protected()==js('base.json')['base']
 assert not DEST.exists()and not STAGE.exists()
 validate_files();offline.handoff();offline.inputs(W);offline.reconcile()
 from audit_stats import recalc
 assert recalc()==js('recount.json')['check']
 print('ready',logs()['jobs'],now(),len(inventory(X,True)))
def finalize():
 check()
 assert not Path('SEAL.json').exists()
 # Regression run without writes to any parent checkout.
 out=subprocess.run([sys.executable,'-B','-X','utf8','test_bind.py','-v'],capture_output=True,check=True)
 put('regression.txt',out.stdout+out.stderr)
 info=logs()
 external=inventory(D)
 put('EXTERNAL.json.gz',external)
 offline.data(D)
 duration=time.time()-START.timestamp()
 environment=safety()
 proof=dict(t0=START.isoformat(),at=now(),seconds=duration,external_files=len(external),external_bytes=totals(external),audit=info,last=environment,protection=protected(),release='local only')
 assert proof['protection']==js('base.json')['base']
 put('resources.json',proof)
 put('RESOURCES.md',f"""# 资源和回收

[报告](REPORT.md) · [机器回执](resources.json) · [阶段时间](events.jsonl) · [吞吐、剩余估时及断点](progress.jsonl) · [9 项回归](regression.txt)

| 项目 | 实测 |
|---|---:|
| 首次读包 | {START.isoformat(timespec='seconds')} |
| 封存前复核 | {proof['at']} |
| 到此墙钟 | {duration/60:.2f} 分钟 |
| 实验阶段 CPU 合计 | {info['cpu']/60:.2f} 分钟 |
| 各阶段墙钟之和（含并发） | {info['sum_wall']/60:.2f} 分钟 |
| 单进程最大工作集 | {info['peak_rss']/1e6:.1f} MB |
| 监测点 | {info['points']} |
| 监测最低可用内存 | {info['ram_min']/1e9:.2f} GB |
| 监测最低剩余空间 | {info['disk_min']/1e9:.2f} GB |
| 封存前剩余 | {environment['disk']/1e9:.2f} GB |
| 外置文件 | {len(external):,} |
| 外置逻辑字节 | {totals(external):,} |

全档，交流供电。上表的墙钟从接包计到打包前，阶段 CPU 只统计 events 中的进程，不含编辑、外部命令和发布本身。GB 使用十进制，逻辑字节不含簇和文件系统开销。所有 {info['jobs']} 个有记录的工作进程均已退出，包括两次保留记录的异常。每一阶段最终进度已到终点。两个先导停靠点已续作并完成逆序复跑。\n\n资源日志有一条缺失。首次 dispatch-cold（PID 17312）与 DH 冷载同秒启动，未留下单独的 start 行。有五次进度和成功结束记录，疑为并发追加时发生覆盖，未补造采样。随后隔离重验全部 179 份符号提交，起止、进度和字节比对均通过。两次核验耗时均计入回执。\n\n原策略、父封存、BV9 凭据与开始相同，未清理历史资产，无新任务和推送。轻量包及其 SHA-256 位于外置实验目录的同级 release 目录。
""")
 validate_files()
 local=inventory(X,True)
 put('MANIFEST.json',dict(local=local,external=fh('EXTERNAL.json.gz'),branch=js('base.json')['branch'],head=HEAD))
 put('SEAL.json',dict(at=now(),manifest=fh('MANIFEST.json'),local_count=len(local),local_bytes=totals(local),external_files=len(external),external_bytes=totals(external),verification=fh('verification.json'),recount=fh('recount.json'),research_only=True))
 offline.seal()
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
 fixed();offline.seal()
 assert protected()==js('base.json')['base'] and not DEST.exists()and not STAGE.exists()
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
 fixed();offline.seal();mirror(DEST)
 base=js('base.json')['base'];snap=protected()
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
