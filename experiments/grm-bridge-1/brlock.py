from brbase import *
from brplay import result,block
from brlabels import root,physical,growth
def lock_main():
 assert snap()==read(X/'baseline.json')
 logs={r['job']:r for r in log('jobs')if 'end'in r and not r['error']}
 p={}
 for k,n in [('parity',32),('pilotbranches',96),('practice',32)]:
  b=list(result(k));assert len(b)==n
  for ref,d in b:
   x=read(U/ref[2]);assert fh(U/ref[2])==ref[3]and x['signature']==d['signature']
  s=sum(read(i)['seconds']+read(i)['extra']for i in (U/'accepted'/k).glob('*.gz'))
  p[k]=dict(completed=n,wall=s,throughput=n/s,battles=sum(x['battles']for r,x in b),bytes=sum(r[4]for r,x in b),cpu=sum(r[6]+x['reader_cpu']for r,x in b)/1e9,candidates=sum(x['calls'].get('card/candidate',0)for r,x in b))
 for k,n in [('pilot',16),('pilotGrowth',8)]:
  units=0;size=0;cpu=0
  for i in range(n):
   a,y=physical(k,i);assert y
   if k.endswith('Growth'):assert np.isfinite(growth('pilot',i)[1]).all()
   q=read(root(k,i));units+=len(q['rows']);cpu+=q['cpu'];size+=sum(root(k,i,key).stat().st_size for key in ['fights','tasks','proof'])
  s=next(z['seconds']for name,z in logs.items()if name.startswith('brphysical-'+k+'-'))
  p[k]=dict(roots=n,physical=units,seconds=s,throughput=units/s,bytes=size,cpu=cpu/1e9)
 assert len(read(X/'parity.json'))==4 and read(U/'data/pilot.json')['ok']==32
 for k in ['network','plain']:
  m=read(U/f'evolution/pilot/{k}.gz')
  p[k]=dict(added=m['unique'],valid=sum(not z['drop']for z in m['rows'][192:]),reuse=sum(z['source']=='reuse'for z in m['bank']))
  assert p[k]['valid']>=64
 rows=[];h=guard();hist=lock('history')['usable']
 for name,nc,b,w,ns in [('S',128,256,16,3),('M',256,1024,32,3),('L',512,4096,64,5),('L+',1024,8192,96,5)]:
  train=2*nc;pool=train+3*nc//4;new=max(0,pool-hist)*3
  natural=4*nc;controls=nc+int(1.45*nc/2)
  # menu4*4, 4 growth opportunities *2 keys *6 cells plus continuous.
  cond=3*nc*16+nc//2*(48+56)
  worlds=natural+controls+new
  estimate=math.ceil((natural*p['practice']['battles']/32+(controls+new)*p['pilotbranches']['battles']/96)+cond)
  disk=math.ceil((worlds*240000+cond*13000+pool*260000+b*250000+3e9)*1.25)
  seconds=natural/p['practice']['throughput']+(new+controls)/p['pilotbranches']['throughput']+cond/min(p[k]['throughput']for k in ['pilot','pilotGrowth'])+3200
  rows.append(dict(tier=name,fit=train,discovery=nc//2,development=nc//4,programs=b,width=w,seeds=ns,menu=nc,growth=nc//2,natural=nc,addSuffix=new,sources=controls,naturalWorlds=natural,physicalUpperConditional=cond,forecastAll=estimate,seconds=round(seconds),peakWithReserve=disk))
 tab('tiers',rows)
 assert h['free']-rows[-1]['peakWithReserve']>110e9 and h['ac']==1
 tag('protocol',dict(head=HEAD,at=now(),streams=fh(X/'streams.json'),history=fh(X/'history.json'),tier='L+',sizes=rows[-1],pilot=p,resources=h,workers=dict(world=[7,2],conditional=[7,2],retry='pause, inspect, reduce parallelism, same identity'),features='BR1/v1. virtual uniform subset, aligned iid priorities 16, printed costs only. No transfer from real test outcomes.',discovery=dict(joint=192,batches=64,tests=128,randomMinimum=32,criterion='CV 4-fold relative squared loss and Brier equal percentile; screened by support, stability and matched finite panel, tie residual and units. Frozen top96 network even if plain appears better. Growth board is the held response of virtual utility on relative pass outcome. No dev refit.',fallback='first viable generated previously unranked if insufficient'),
  train=dict(epochs=20,batch=64,seeds=SEEDS,loss=[1,.65,.22,.18,.16,.12],lr=[.0008,.0002],last=True,menu=2048,growth=512),
  policy=dict(arms=ARMS,prediction='mean p(clear2|one shot then L)',tie='display 0,1,2 then skip',control='Official P2 unchanged; only verified regular card menus',visibility='root public state, observed context and projections; no seed/features from labels. Standard stream fixed by public pre-deck.'),
  acceptance=dict(menu='first 1024 usable regular-menu worlds in reserved order, uniform qualifying step by separate stream. Hooks incompatible with fixed protocol logged without replacement. Four keys two room strata actual/full.',growth='first 512 eligible ancestors with own 2+ subsequent menus in same act, ordered subsets up to 5, 4 suffixes (cycle if sparse) each two independent keys. Fixed original resources. Continuous first suffix incl root. Adaptation L. Four-cell actual second award. No donor pool.',natural='first 1024 registered with all 4 arms; no replacement',staging='freeze all heads before any independent play. conditional menu picks sealed before battle. Unresolved, prefix, death, unsupported separately.'),
  statistics=dict(primary='M-X clear2',secondary=['M-L','Phi-X'],replicates=10000,unit='paired world, aggregate tasks then bootstrap, percentile .025/.975',bound='assign missing endpoint [0,1] for each pair',cases=['first rescue M-X by roster index','first loss M-X by roster index','highest M first divergent predicted success among M deaths (index tie)'],diagnostics='root mean net MAE/death Brier, pair loss errors vs skip and other cards, actual selection and enemy-aware oracle separate, growth change of signed net, unseen sorted deck+relic fingerprint subset'),
  files=files('brfeatures.py brmath.py brforge.py brsearch.py brtrain.py brpolicy.py brpanel.py brgrowth.py brlive.py brlabels.py brplay.py')))
 print(rows[-1],now())
if __name__=='__main__':
 with job():lock_main()
