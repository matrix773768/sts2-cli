from db import *
import platform
def cost():
 assert snap()==read(X/'baseline.json')
 rows=log('jobs');done=[r for r in rows if 'end'in r]
 receipt=readtab('receipts');pilot=readtab('pilot')
 cpu=sum(float(r['cpu'])for r in receipt);eng=sum(float(r['cpu'])for r in pilot)/1e9
 stamps=[z['status']for z in log('progress')]+[z[k]for z in rows for k in ('start','end')if k in z]+[health()]
 mem=max(z['peak']for z in stamps)
 refs=[r for k in ['inner','paired','pilot']for r in read(U/f'retrain/{k}/index.json')]
 used=Counter()
 for p in U.rglob('*'):
  if p.is_file():used[p.relative_to(U).parts[0]]+=p.stat().st_size
 count=Counter()
 for k in ('menu','growth'):
  for line in receipt:
   if line['role']!=k:continue
   for field in ('logical','physical','valid','death','negative','excluded'):count[k+'-'+field]+=int(line[field])
 records=[]
 for name in sorted({z['job']for z in done}):
  v=[z for z in done if z['job']==name]
  records.append(dict(job=name,trials=len(v),failed=sum(bool(z['error'])for z in v),seconds=sum(z['seconds']for z in v),pythonCPU=sum(z['cpu']for z in v),rss=max(z['end']['peak']for z in v)))
 tab('cost',records)
 seconds=sum(v['seconds']for v in done if v['job'].startswith(('drun-menu','drun-growth')))
 stats=dict(at=now(),wallUntilCost=elapsed(),minFree=min(z['free']for z in stamps),minRAM=min(z['ram']for z in stamps),maxControllerRSS=mem,gpuPeak=max([r['peak']for r in refs]+[lock('safe-'+k)['peak']for k in ('T','S','Sstar')]+[lock('guard_clusters')['peak']]),gpuTrainElapsed=sum(r['wall']for r in refs),environment=dict(python=sys.version,numpy=np.__version__,torch=refs[0]['torch'],orjson=orjson.__version__,device=refs[0]['device'],logical=os.cpu_count(),system=platform.platform()),nativeCPUSeconds=cpu,pilotCPUSeconds=eng,conditionalWall=seconds,fps=(count['menu-physical']+count['growth-physical'])/seconds,pythonControllerCPU=sum(r['cpu']for r in done),account='Observed controller CPU and independent native worker meter are partial. Concurrent jobs overlap. Local interventions, preflight, proof readers and compilation outside these meters.',counts=count,bytes=sum(used.values()),categories=used,snap=snap()['head'],parent=fh(D/'SEAL.json'))
 put(X/'cost.json',stats);print({k:v for k,v in stats.items()if k not in ('categories','environment','account')})
if __name__=='__main__':cost()
