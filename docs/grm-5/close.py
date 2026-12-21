from base5 import *
import zipfile,re
def inventory(d,skip=()):
 return {p.relative_to(d).as_posix():[p.stat().st_size,fh(p)]for p in sorted(d.rglob('*'))if p.is_file()and p.relative_to(d).parts[0]not in skip}
def public_log():
 # The original failure representation may contain an isolated challenge input.
 # Emit a fresh structured file from permitted columns, never copy the private traceback.
 raw=Path('runs.jsonl').read_bytes()
 notes=iter(['g17 certificate tie rounding','float64 sample stream serialization'])
 for r in map(orjson.loads,raw.splitlines()):
  assert set(r)<=set('at job start end wall cpu issue'.split())
  if r.get('issue') and r['job']=='certify':r['issue']=next(notes)
  yield r
def process():
 pending=set();seen={};issues=[];samples=[];cpu=0.
 for r in public_log():
  if 'start'in r:
   v=r['start'];key=(r['job'],v['pid']);assert key not in pending;pending.add(key);seen[key[1]]=v['at']
  else:
   v=r['end'];pending.remove((r['job'],v['pid']));cpu+=r['cpu']
   if r['issue']:issues.append([r['job'],r['issue']])
  samples.append(v)
 assert not pending
 script='Get-Process -Id '+','.join(str(pid)for pid in seen)+' -ErrorAction SilentlyContinue | ForEach-Object { Write-Output "$($_.Id) $($_.StartTime.ToUniversalTime().ToString(\'o\'))" }'
 probe=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',script],capture_output=True,creationflags=0x08000000)
 assert not probe.stderr
 active=[]
 for row in probe.stdout.decode('ascii').strip().splitlines():
  pid,dt=row.split()
  if datetime.datetime.fromisoformat(dt[:19]+'+00:00')<=datetime.datetime.fromisoformat(seen[int(pid)])+datetime.timedelta(seconds=1):active.append(int(pid))
 assert not active
 events=[(r['job'],k,r[k]['at'],r[k]['pid'])for r in public_log() for k in ('start','end') if k in r and r[k]['power']!=1]
 if events:
  assert events==[('cold-CH','end','2026-12-21T22:01:56+08:00',21460)]
  assert read('powercheck.json')['cold_table']==fh('tables/cold-CH.csv')
  assert any(r['job']=='cold-CH-AC'and 'end'in r and r['issue']is None for r in public_log())
 samples.append(guard(gpu=True));logs=[read(q)['health']for q in (X/'state').glob('*.json')]
 assert all(x['power']==1 for x in logs)
 return dict(power_events=events,active=active,pids=len(seen),issues=issues,end=samples[-1],cpu=cpu,min_gb=min([x['free']for x in samples]+[int(x['free'])for x in logs])/1e9,min_ram=min([x['ram']for x in samples]+[int(x['ram'])for x in logs]),ac=all(x['power']==1 for x in samples))
def finish():
 assert not (X/'SEAL.json').exists()
 assert fh('plan.json')=='84100b2cb4176a1e255f9c1222831b50bb735a9ef0f72161d236fbbf80338131'
 assert read('parent.json')==audit()
 assert all(fh(k)==h for k,h in read('plan.json')['inputs'].items())
 assert fh(OUT/'parent.npz')==read('frozen.json')['table']
 assert fh('weights.json')=='795bd12bbf7654a3b57348b347520d69a6020deaa20497376b92d6344eb1810c'
 for a in ARMS:
  t=OUT/'train'/a
  assert all(fh(t/(f+'.pt'))==h for f,h in read(t/'end.json')['weights'].items())
  assert read(OUT/f'test/{a}/complete.json')['weights']==fh('weights.json')
  assert (X/f'tables/cold-{a}.csv').is_file()
 for p in X.rglob('*.py'):
  if 'tmp'not in p.parts:compile(p.read_bytes(),str(p),'exec')
 for p in ('REPORT.md','METHOD.md','CASES.md','REPRODUCE.md'):
  for url in re.findall(r'\]\(([^)]+)\)',Path(p).read_text('utf-8')):
   assert url in ('LEDGER.md','SEAL.json')or Path(url).is_file(),url
 import xml.etree.ElementTree as ET
 for p in (X/'figures').glob('*.svg'):ET.parse(p)
 for v in ['verify.py','kit/test_contract.py','recheck.py']:
  subprocess.run([sys.executable,'-B','-X','utf8',v],check=True)
 proc=process();assert proc['end']['power']==1 and proc['min_gb']>129
 assert git('status','--short')==read('parent.json')['dirty']
 put(T/'private-jobs.jsonl',Path('runs.jsonl').read_bytes())
 put('jobs-public.jsonl',b''.join(enc(r)+b'\n'for r in public_log()))
 b=inventory(OUT);total=sum(z[0]for z in b.values());assert not any(k.endswith('.part')for k in b)
 print(now(),proc,total,len(b))
 put('resource.json',proc)
 rows=loadtab('learning');inf=loadtab('inference')
 peak=max(int(z['peak'])for a in ARMS for z in read(OUT/f'test/{a}/complete.json')['records'])
 warm=max(int(z['peak'])for a in ARMS[:4]for z in read(OUT/f'train/{a}/log.gz'))
 put('LEDGER.md',f"""# 执行与资源账本

本地时间从 2026-12-21 21:19:32（UTC+8）起，到封存前复核共 {(time.time()-start['first'])/60:.1f} 分钟。含用户移动电脑的暂停时间，暂停确认至恢复约 18 分 17 秒。封存时刻见 SEAL.json。固定基点 7d2ab61dbb94bd1e22cfd4d6581ff11af1c839da。没有硬时限，按 L+ 预定更新和验收清单结束。

- 主机 16 个逻辑处理器，RTX 4050 Laptop，PyTorch 2.12.0+cu130。上层采用 CPU 单线程批量矩阵、四个独立训练作业，直接预测在同一输入 D 进程内更新。无本轮 CUDA 训练或 GPU 计时负担。现有 GPU 状态仅作健康检查。
- 两个稳定块较慢的训练速度 13.13 更新/秒，单题端到端测量上界约 0.72 毫秒，按 25% 余量折算每百万题约 900 秒。先导估算与锁定条件见 design.json、plan.json 和 tables/pilot.csv。128 步实测可能慢于先导的 20 步。课程状态 ETA 按最近块推算当前级上限。
- 登记 Python 作业累计 CPU {proc['cpu']:.2f} 秒，含登记重试，不含交互检查、独立原生子进程或 Git。分臂训练块累计 {sum(float(z['seconds'])for z in rows):.2f} 秒。盲测各臂累计 {sum(float(z['wall'])for z in inf):.2f} 秒。多作业有时间重叠，不能相加当作总墙钟。
- 训练单进程采样峰值 {warm/1e9:.3f} GB，盲测单进程峰值 {peak/1e9:.3f} GB。最低剩余内存 {proc['min_ram']/1e9:.3f} GB。最低采样磁盘剩余 {proc['min_gb']:.3f} GB，按十进制。全程保留 24 GB 在途和 5 GB 收尾，另留 100 GB 硬底线。外置 {len(b):,} 个文件共 {total:,} 字节，轻量文件另见封存。
- 确认正式配置、旧父资产以及 BV9 控制文件的哈希不变。登记 PID 数 {proc['pids']}，封存前存活数 0，所有本轮原生子进程均同步返回。未触碰历史未跟踪目录。未运行正式训练以外的环境、整战、自然跑局、后续研究或策略发布。

所有作业启动和训练块检查时均有交流供电。初次 CH 冷载结束采样为电池供电，故 resource.json 中 ac 为 false。恢复供电后复验 CH 的完整主测与预定迁移抽样，表格逐字节一致，见 [复核记录](powercheck.json)。没有重开 L6。

## 已结清的工程情况

见 [异常说明](ISSUES.md) 和 [公开登记记录](jobs-public.jsonl)。登记作业失败共 {len(proc['issues'])} 次。训练及终测按原预锁名单和末点，技术缺失不以追加样本代替。解码器自身的非法操作与预算失败仍在主分母。各阶段可恢复位置见 state 目录。计划摘要 {fh('plan.json')}，六臂冻结索引摘要 {fh('weights.json')}。本地提交号在提交后的单次 Git 核对中给出。
""")
 state('closing',n=201728,eta=0,resume='weights.json',external_bytes=total)
 name='GRM-5-light.zip'
 a=inventory(X,('tmp','runs.jsonl','MANIFEST.json','SEAL.json',name,name+'.sha256'))
 assert 'runs.jsonl' not in a and 'jobs-public.jsonl' in a
 assert not any(k.endswith('.part')for k in a)
 assert not any(k.endswith(('.pt','.npz','.gz','.exe'))for k in a)
 m=put('MANIFEST.json',dict(local=a,external=b))
 seal=dict(manifest=m,at=now(),elapsed=time.time()-start['first'],parent=read('parent.json')['head'],bv9_parked=True,workers=0,counts=[len(a),len(b)],bytes=[sum(p[0]for p in v.values())for v in [a,b]],weights=fh('weights.json'),main=fh('tables/main.csv'),verified=fh('tables/audited-cost.csv'))
 put('SEAL.json',seal)
 buf=io.BytesIO()
 with zipfile.ZipFile(buf,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6)as z:
  for f in list(a)+['MANIFEST.json','SEAL.json']:z.write(f,'GRM-5/'+f)
 h=put(name,buf.getvalue());put(name+'.sha256',h+'  '+name+'\n')
 print(seal,h,len(buf.getvalue()),flush=True)
 subprocess.run([sys.executable,'-B','-X','utf8','offline.py','--external',str(OUT),'--zip'],check=True)
if __name__=='__main__':finish()
