from base4 import *
import zipfile,re
def inventory(d,skip=()):
 return {p.relative_to(d).as_posix():[p.stat().st_size,fh(p)]for p in sorted(d.rglob('*'))if p.is_file()and p.relative_to(d).parts[0]not in skip}
def process():
 pending=set();seen={};issues=[];samples=[];cpu=0.
 for r in map(orjson.loads,Path('runs.jsonl').read_bytes().splitlines()):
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
 samples.append(guard(gpu=True));logs=loadtab('train-timing')+loadtab('infer')
 return dict(active=active,pids=len(seen),issues=issues,end=samples[-1],cpu=cpu,min_gb=min([x['free']for x in samples]+[int(x['free'])for x in logs])/1e9,min_ram=min([x['ram']for x in samples]+[int(x['ram'])for x in logs]),ac=all(x['power']==1 for x in samples))
def finish():
 assert not (X/'SEAL.json').exists()
 assert fh('plan.json')=='47c1a4e78604c33e607c2f557d33844a34192b45fb7038ddd6fad1b7afed553e'
 assert read('parent.json')==audit()
 assert all(fh(k)==h for k,h in read('plan.json')['inputs'].items())
 assert fh(OUT/'train/ckpt12288.pt')==read('train-freeze.json')['ckpt']
 assert read('train-resume.json')['identical']==12288 and read('cross.json')['whole']==186368
 assert not any(int(v['wrong'])for v in loadtab('broadcast'))
 assert all(v['paired']=='1792'for v in loadtab('review'))
 assert fh(OUT/'train/cache.npz')==read('prediction-lock.json')['cache']
 for p in X.rglob('*.py'):
  if 'tmp'not in p.parts:compile(p.read_bytes(),str(p),'exec')
 for p in ('REPORT.md','METHOD.md','CASES.md','REPRODUCE.md'):
  for url in re.findall(r'\]\(([^)]+)\)',Path(p).read_text('utf-8')):
   assert url in ('LEDGER.md','SEAL.json')or Path(url).is_file(),url
 subprocess.run([sys.executable,'-B','-X','utf8','verify.py'],check=True)
 proc=process()
 assert proc['ac']and proc['min_gb']>119 and len(proc['issues'])==3
 assert git('status','--short')==read('parent.json')['status']
 b=inventory(OUT);total=sum(z[0]for z in b.values())
 assert all(not k.endswith('.part')for k in b)
 print(now(),proc,total,len(b))
 put('resource.json',proc)
 put('LEDGER.md',f"""# 资源、异常与封存

## 执行边界

启动于 2026-12-21 19:35:57（本地 UTC+8），至封存前核对用时 {(time.time()-start['first'])/60:.1f} 分钟。封存确切时刻和耗时见 SEAL.json。无硬墙钟上限。先导后 L+ 批处理估算含 25% 余量约 993 秒，不包含后续实现、异常复核、编写报告及本地提交。两个稳定块的较慢吞吐为每秒 135.98 次并行训练更新、4,049.81 次原生单动作、3,214.31 次单侧推演、3,901.44 次单侧复核。计时细项见 pilot.json 和 tables。

- 记录的 Python 作业累计 CPU {proc['cpu']:.2f} 秒，含失败和复演，不含独立 Rust 子进程、编译器、交互检查和提交。主训练墙钟 108.38 秒，其中同步计时的更新和开发块共 96.69 秒。GPU 为 RTX 4050 Laptop。主训练 PyTorch 分配峰值 290,892,800 字节，采样温度最高 55°C。GPU 块时间含调度与开发，不等于纯内核占用，未测电耗。
- 先导进程峰值工作集 697,917,440 字节，独立复演记录峰值 663,425,024 字节。采样最低剩余内存 {proc['min_ram']/1e9:.2f} GB，最低剩余磁盘 {proc['min_gb']:.3f} GB，交流供电。预留 14 GB 峰值和 5 GB 收尾后超过 100 GB 底线。外置 {len(b)} 个文件，共 {total:,} 字节，不含重复轻包。
- 旧资产清单 GRM-2、GRM-3、GRM-3-DIAG-1 全量复核，版本、正式配置和 BV9 三个控制文件不变。登记进程 {proc['pids']} 个，封存前活跃 0。所有执行器同步返回，未发起后台实验、自然跑局、完整战斗、后续训练、策略变更或推送。旧工作树两项未跟踪内容保持原样。
- 任务书原件见 SHA256SUMS，计划 SHA-256 为 {fh('plan.json')}。末步权重 SHA-256 为 {fh(OUT/'train/ckpt12288.pt')}。清单、封存及本地提交分开，提交号由提交后的 Git 核对提供。

## 失败记录

1. 先导首次读取 Windows 进程内存时伪句柄宽度不正确。改成指针宽度并按正确的结构长度重测三块。
2. 独立复核逆序先进入合成域，新增干扰项的语法尚未预热。将该语法加入复核预热，按原顺序从头完成。正式预测和既有锁未改动。
3. 逐候选复核打印摘要时，合成组没有基础攻击数值字段。改为缺项计零后重读原预测，原输出表按字节一致。正式样本未替换。

这三次登记失败均已结清。另有交互式只读查询因空字段取值而重查，未影响数据。所有真实结论限于冻结模拟核心的可识别投影。底层两个构建有共用代码，不提供与游戏客户端的独立一致性保证。
""")
 name='GRM-4-light.zip'
 a=inventory(X,('tmp','MANIFEST.json','SEAL.json',name,name+'.sha256'))
 assert not any(k.endswith('.part')for k in a)
 manifest=put('MANIFEST.json',dict(local=a,external=b))
 seal=dict(manifest=manifest,at=now(),elapsed=time.time()-start['first'],parent=read('parent.json')['head'],bv9_parked=True,workers=0,counts=[len(a),len(b)],bytes=[sum(p[0]for p in v.values())for v in [a,b]],results=read('cross.json'))
 put('SEAL.json',seal)
 buf=io.BytesIO()
 with zipfile.ZipFile(buf,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6)as z:
  for f in list(a)+['MANIFEST.json','SEAL.json']:z.write(f,'GRM-4/'+f)
 h=put(name,buf.getvalue());put(name+'.sha256',h+'  '+name+'\n')
 print(seal,h,Path(name).stat().st_size)
 subprocess.run([sys.executable,'-B','-X','utf8','offline.py','--external',str(OUT),'--zip'],check=True)
if __name__=='__main__':finish()
