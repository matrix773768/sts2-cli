from core import *
import re,zipfile
import xml.etree.ElementTree as ET
from check_tables import check as verify_tables
def inventory(base,ex=()):
 return {f.relative_to(base).as_posix():[f.stat().st_size,fh(f)]for f in sorted(base.rglob('*'))if f.is_file()and f.relative_to(base).parts[0]not in ex}
def resources():
 logs=[json.loads(v)for v in Path('events.jsonl').read_bytes().splitlines()]
 live=set();samples=[];faults=[];cpu=0;starts=0
 for r in logs:
  if 'start'in r:
   v=r['start'];live.add((r['job'],v['pid']));starts+=1
  else:
   v=r['end'];live.remove((r['job'],v['pid']));cpu+=r['cpu']
   if r.get('issue'):faults.append(dict(job=r['job'],fault=r['issue']))
  samples.append(v)
 assert not live
 obs=[js(f)for f in D.glob('*.check')]
 assert len(obs)==136 and all(fh(D/(t['key']+'.npz'))==t['sha'] and t['plan']==fh('plan.json') for t in obs)
 samples += [r['health']for r in obs]+[safety(),js('inputs.json')['health'],js('plan.json')['health']]
 for a in ARMS:assert all(t['job'] in [r['job']for r in logs if 'end'in r and not r['issue']] for t in [dict(job=k+'-'+a)for k in ['infer','record','cold','path']])
 assert all(r['ac']==1 for r in samples) and min(r['disk']for r in samples)>112e9
 timing=[dict(arm=a,arrays=sum(r['key'].startswith(a)for r in obs),array_seconds=sum(r['elapsed']for r in obs if r['key'].startswith(a)))for a in ARMS]
 return dict(min_free=min(r['disk']for r in samples),min_ram=min(r['ram']for r in samples),peak=max(r['peak']for r in samples),cpu_s=cpu,clock=(time.time()-START.timestamp()),at=now(),registered=starts,active=len(live),faults=faults,stages=timing)
def preflight():
 check();inputs()
 for f in X.glob('*.py'):compile(f.read_bytes(),str(f),'exec')
 for k in ['REPORT.md','METHOD.md','CASES.md','REPRODUCE.md','ADAPTER.md']:
  for v in re.findall(r'\]\(([^)]+)\)',Path(k).read_text('utf8')):
   assert Path(v).is_file() or v in ['SEAL.json','LEDGER.md','MANIFEST.json','resource.json'],v
 for p in (X/'figures').glob('*.svg'):ET.parse(p)
 assert len(list((X/'figures').glob('*.svg')))==3
 subprocess.run([sys.executable,'-B','-X','utf8','verify.py'],check=True)
 assert protected()==js('inputs.json')['base']
 checked=verify_tables();pr=resources()
 print('check',checked,pr,flush=True)
 return pr,checked
def seal():
 assert not Path('SEAL.json').exists()
 pr,checked=preflight()
 b=inventory(D);external=sum(v[0]for v in b.values())
 assert not any(k.endswith(('.partial','.pt'))or 'l6'in k.lower()or 'challenge'in k.lower()for k in b)
 put('resource.json',pr)
 put('LEDGER.md',f"""# 执行与封存账本

开始于 {START.isoformat()}，封存前检查为 {pr['at']}，约 {pr['clock']/60:.1f} 分钟。统计以本机 UTC+8 时钟为准，包含程序编写、等待、复核和整理。关闭时间见 [回执](SEAL.json)。登记作业 {pr['registered']} 次，收尾存活数 {pr['active']}。异常记录见 [适配说明](ADAPTER.md) 与 [登记](events.jsonl)。

- 生产 136 个分臂分时点结果文件，计 {checked['scored']:,} 个行次。含旧题、阈值变体和辅助提交，不代表独立世界数。另有 {checked['cold']:,} 个冷载复核行次。每份数组的哈希、计划身份、生产耗时与当时资源在同名 .check 文件。
- CPU 作业单线程，四臂并行。登记 Python 作业的进程时间共 {pr['cpu_s']:.1f} 秒，含登记的早期退出，不含交互脚本、入口预检与 Git。峰值单进程工作集 {pr['peak']/1e9:.3f} GB，最低可用内存 {pr['min_ram']/1e9:.3f} GB，最低采样盘余 {pr['min_free']/1e9:.3f} GB。电源检查均为交流供电，运行门槛为 100 GB 硬底线外预留 12 GB。
- 外置 {len(b):,} 个文件共 {external:,} 字节。外置根目录为 sts2-assets/experiment-logs/grm-5-diag-1/run01。每个文件的相对路径、长度和 SHA-256 见 [清单](MANIFEST.json)。本轮没有新增权重。
- 冻结输入清单 {fh('inputs.json')}。执行计划 {fh('plan.json')}。分析代码 {fh('analysis-lock.json')}。父版权重、运行代码、已用题目和原始表格按输入清单复验，正式配置与 BV9 停靠控制摘要保持不变。历史资产只读。无推送、晋级、后续任务或恢复主线。
""")
 archive='GRM-5-DIAG-1-light.zip'
 a=inventory(X,('tmp',archive,archive+'.sha256','MANIFEST.json','SEAL.json'))
 assert not any(k.endswith(('.pt','.npz','.gz','.exe','.partial')) for k in a)
 h=put('MANIFEST.json',dict(local=a,external=b))
 put('SEAL.json',dict(manifest=h,counts=[len(a),len(b)],sizes=[sum(v[0]for v in a.values()),external],at=now(),plan=fh('plan.json'),checked=checked,workers=0,head=protected()['head'],bv9_parked=True,main=fh('tables/transitions.csv')))
 buf=io.BytesIO()
 with zipfile.ZipFile(buf,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6)as z:
  for k in list(a)+['MANIFEST.json','SEAL.json']:z.write(X/k,'GRM-5-DIAG-1/'+k)
 digest=put(archive,buf.getvalue());put(archive+'.sha256',digest+'  '+archive+'\n')
 print('light',len(buf.getvalue()),digest,flush=True)
 subprocess.run([sys.executable,'-B','-X','utf8','offline.py','--zip','--external','--inputs'],check=True)
if __name__=='__main__':
 if '--verify-only'in sys.argv:preflight()
 else:seal()
