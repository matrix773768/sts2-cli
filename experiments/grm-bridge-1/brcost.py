from brbase import *
def main():
 cost=[];worlds=[];dup=set()
 for p in sorted((U/'accepted').glob('*')):
  if p.name=='anchor-fit-2021131487':continue
  n=0;cpu=reader=total=size=wall=0;meters=Counter()
  for f in sorted(p.glob('*.gz')):
   a=read(f);wall+=a['seconds']+a['extra']
   for r,d in zip(a['refs'],a['reads'],strict=True):
    assert r[2]not in dup;dup.add(r[2])
    n+=1;cpu+=r[6];reader+=d['reader_cpu'];size+=r[4];total+=d['battles']
    meters.update(d['counts'])
  worlds.append(dict(section=p.name,worlds=n,battles=total,cpu=cpu/1e9,reader=reader/1e9,acceptedBytes=size,blockWall=wall,b=meters['b_passed'],c=meters['c_passed']))
 for p in sorted((U/'fights').glob('*')):
  n=cpu=sz=0;meters=Counter()
  for x in p.glob('*.gz'):
   a=read(x);sz+=x.stat().st_size;cpu+=a['cpu']
   for q in a['rows']:
    n+=1;meters.update(q['counts']);assert q['proof']=='FULL'
  cost.append(dict(section=p.name,battles=n,cpu=cpu/1e9,acceptedBytes=sz,b=meters['b_passed'],c=meters['c_passed']))
 tab('world-cost',worlds);tab('conditional-cost',cost)
 gp=[z['util_memory_power']for z in log('gpu')if len(z['util_memory_power'])==3]
 m=[read(x)for x in (U/'models/fit').glob('*-*.json')]
 assert len(m)==15
 ram=[z['status']for z in log('progress')+log('gpu')]+[z.get('end',z.get('start'))for z in log('jobs')]
 k=dict(start=CLOCK['t0'],asof=now(),elapsed=elapsed(),worlds=sum(x['worlds']for x in worlds),world_battles=sum(x['battles']for x in worlds),conditionals=sum(x['battles']for x in cost),auditedNativeSeconds=sum(x['cpu']+x.get('reader',0)for x in cost+worlds),minimumSampledFree=min(h['free']for h in ram),minimumAvailableRAM=min(h['ram']for h in ram),gpuMean=float(np.mean([z[0]for z in gp])),gpuPeak=max(z[1]for z in gp),gpuSamples=len(gp),cudaSeconds=sum(z['gpu_ms']for z in m)/1000,params=m[0]['parameters'],peakCUDA=max(z['peak']for z in m),initialFree=ram[len(log('progress'))+len(log('gpu'))]['free'])
 put(X/'cost.json',k);print(k)
if __name__=='__main__':
 with job():main()
