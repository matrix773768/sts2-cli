"""Seal the exact support of the pre-registered campaigns. Draw the cold sample afterwards."""
from pobase import *
import tgtrial as tr,tgpairs,tgthird,tgmetrics as m,polab,pocold,multiprocessing as mp
def stage(paired,tag):
 p=Q/('paired'if paired else 'trials')/tag
 if paired:
  group=read(p/'results.gz')
 else:
  group=[r for g in sorted((p/'index').glob('*.gz'))for r in read(g)]
 assert group or tag=='third'
 return [(r[-1]['path'],r[-1]['size'],r[-1]['hash'])for r in group]
def seal():
 assert not (Q/'release-data.json').exists()
 plan=dict()
 for pairing,tags in [(False,['confirm','pilot','extra','mechanisms','assign','timing','third']),(True,['actual','lead','repeat','reserved','third'])]:
  for label in tags:
   p=Q/('paired'if pairing else 'trials')/label
   if not (p/'index').exists():continue
   rows=stage(pairing,label)
   assert len(set(z[0]for z in rows))==len(rows)
   if label=='confirm':assert len(rows)==read(X/'protocol.json')['n']
   for k,n,h in rows:assert (p/k).stat().st_size==n
   plan[p.relative_to(Q).as_posix()]=rows
 assert 'trials/confirm'in plan and 'paired/repeat'in plan and 'paired/reserved'in plan
 put(Q/'release-data.gz',plan)
 put(Q/'release-data.json',dict(at=now(),records=bind(Q/'release-data.gz',Q),runs={k:len(v)for k,v in plan.items()},protocol=fh(Q/'protocol.json')))
 print(now(),sum(map(len,plan.values())),fh(Q/'release-data.json'))
def init(p,slots,cert):
 tgpairs.init(p,slots,cert)
 if not cert:tgthird.install_transfer()
def synth(args):
 label,item,alternate=args
 file=Q/label/item[0];assert file.stat().st_size==item[1] and fh(file)==item[2]
 r=read(file);i,j=r['i'],r['j']
 origin=r.get('origin','AF')
 if label.endswith('/third'):origin='R3'
 b=tgthird.entry(i,j,'R3')if origin=='R3'else tr.entry(i,j,origin)
 assert b['hash']==r['entry']
 a=r['record'];cfg=r['cfg']
 x,c=tr.one(b,cfg)
 assert x['verified'] and m.auditsteps(x['world'],cfg)
 u=tr.sem(a);v=tr.sem(x)
 assert u==v,(item,pocold.field_diff(u,v))
 if alternate:
  y,_=tr.one(b,dict(cfg,alternate=True));z=tr.sem(y)
  assert u==z,(item,pocold.field_diff(u,z))
 ref=dict(domain=label,raw=item,seed=r['seed'],i=i,j=j,alternate=alternate,proof=sig(u),commands=x['world']['steps'],full=True,nested=c['submitted'])
 return ref
def run(tag='cold',workers='6'):
 if tag=='stage':return seal()
 a=read(Q/'release-data.json');plan=read(resolve(a['records'],Q))
 seed=fh(Q/'release-data.json');results=[]
 for keyed in [False,True]:
  group=[]
  for label,rows in plan.items():
   if (label in ['paired/repeat','paired/reserved'])!=keyed:continue
   r=sorted(rows,key=lambda x:sig([seed,label,x]))
   if label=='trials/confirm':
    for k in ('-P.gz','-F.gz','-F1.gz'):group.extend([[label,x,True]for x in [q for q in r if q[0].endswith(k)][:5]])
   else:group.extend([[label,x,False]for x in r[:4]])
  p=Q/'restore'/tag/str(int(keyed))
  polab.prepare(p,'f2',group)
  with ProcessPoolExecutor(int(workers),initializer=init,initargs=(p,mp.Value('i',0),'key2'if keyed else ''))as pool:
   for r in pool.map(synth,group):results.append(r)
 assert fh(Q/'release-data.json')==seed
 put(X/'cold.json',dict(release=a,seal=seed,results=results,checker=fh(HERE/'tgcold.py')))
 print(now(),len(results),sum(t['alternate']for t in results),sum(t['nested']for t in results))
