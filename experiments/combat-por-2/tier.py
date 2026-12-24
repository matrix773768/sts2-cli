"""Pilot includes both downstream re-read and double inventory cost. One-way dose lock."""
from pobase import *
import series
from statistics import mean
def passport(tags):
 files=[p for t in tags for p in (Q/'runs'/t).rglob('*')if p.is_file()]
 files.extend(p for t in ['review/pilot','repeat/pilot']for p in (Q/t).rglob('*')if p.is_file())
 files=sorted(files)
 begin=clock()
 with ThreadPoolExecutor(4)as pool:x=list(pool.map(fh,files))
 t=clock()
 with ThreadPoolExecutor(4)as pool:y=list(pool.map(fh,reversed(files)))
 assert x==y[::-1];dt=clock()-t
 records=[[f.relative_to(Q).as_posix(),f.stat().st_size,h]for f,h in zip(files,x)]
 p=Q/'pilot.json.gz'
 put(p,records)
 return dict(first=t-begin,second=dt,count=len(files),bytes=sum(z[1]for z in records),receipt=bind(p,Q))
def meter(tag):
 f,=[f for f in (Q/'meter').glob('series-*.jsonl') if orjson.loads(f.read_bytes().splitlines()[0])['args'][1]==tag]
 x=[orjson.loads(v)for v in f.read_bytes().splitlines()]
 assert x[-1]['active']==x[-1]['exit']==0 and x[-1]['drained']
 return dict(peak=x[-1]['jobPeakCommit'],minFree=min(t['free']for t in x),minRAM=min(t['ram']for t in x),write=x[-1]['write'],user=x[-1]['user'],kernel=x[-1]['kernel'])
def main():
 with writer():
  z=verify()
  assert not (Q/'tier.json').exists()
  tags=['D0','PF','PN','T0','Cost']
  info={k:read(Q/'runs'/k/'done.json')|dict(host=meter(k))for k in tags}
  assert all(v['ok']==v['n']for v in info.values())
  checks=read(Q/'review/pilot/done.json')['tracks']
  cold=read(Q/'repeat/pilot/verified.json')
  assert cold
  inventory=passport(tags)
  rate=(inventory['first']+inventory['second'])/inventory['bytes']
  for tag,m in info.items():
   m['b']=m['bytes']/m['n']
   m['s']=(m['seconds']+checks.get(tag,{}).get('seconds',m['seconds']*.28))/m['n']+m['b']*rate
  doses=[];chosen=None
  for stage,roots,dev,fights,natural in [('S',4096,64,128,256),('M',16384,128,384,1024),('L',65536,256,768,3072),('L+',131072,512,1536,6144)]:
   c=math.ceil(roots/info['T0']['teach']*96*1.06)
   weights=dict(T0=max(0,c-96),D0=dev-32+fights,PF=dev+fights+192,PN=natural*.8+96)
   value=lambda k:sum(info[t][k]*w for t,w in weights.items())
   # 14% size headroom plus fixed 2GB for proofs, costs, sidecars, cold, review and staging.
   free=safe()['free'];forecast=math.ceil(value('b')*1.14+2e9)
   spec=dict(tier=stage,trainRoots=roots,trainCap=c,dev=dev,fight=fights,world=natural,
       bytes=value('b'),high=forecast,projectedFree=free-forecast,hours=value('s')/3600,
       qualified=free-forecast>75e9 and min(q['host']['minRAM']for q in info.values())>3.9e9)
   if spec['qualified']:chosen=spec
   doses.append(spec)
  assert chosen
  doc=dict(**chosen,at=now(),roster=fh(Q/'roster.gz'),start=z,inputs=info,second=checks,
   seal=inventory,cold=fh(Q/'repeat/pilot/verified.json'),choices=doses,workers=8,openCap=192,
   k=12,expansions=56,depth=5,training='cyclic Safe/I/II; chronological ancestor and step prefix, batches of 96 until target',
   schedule='one confirmation only, including all failures. Pair and reverse cyclic order. Training dose by valid root count only.',
   prior='No new submissions, training or test of other projects. 70 decimal GB user floor, 75 dispatch hold. No cleanup.',
   fit='Epoch 10 average of three fixed seeds. Nominate higher ancestor-weighted dev HP gain over own H, then lower mean CPU, then II-L.',
   nomination='Complete paired ancestors for nomination. Donor is Official/Wide in balanced seeded blocks of two. Technical miss retained.',
   base=fh(Q/'i-lock.json'))
  h=put(Q/'tier.json',doc);assert h==put(X/'tier.json',doc)
  event('pilot and dose freeze',digest=h)
  print(now(),h,chosen)
if __name__=='__main__':main()
