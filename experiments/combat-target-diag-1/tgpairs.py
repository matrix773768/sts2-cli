"""Change exactly one commitment from a common public root and then give both branches back to P.
Pre-registered diagnostic keys have their own proof executable, independent of the policy worker."""
from pobase import *
import tgtrial as tr,tgmetrics as m,polab,tgpanel,poentry,multiprocessing as mp,poread,gc
def salt(root,domain,k):return int(sig(['target-v4-public-root',ZIPHASH,domain,root['seed'],root['j'],root['at'],root['public'],k])[:15],16)
def init(p,slots,cert):
 polab.boot(p,slots)
 if not cert:return
 lab=polab.live.nv.LAB
 exe=resolve(read(Q/'build'/cert/'meta.json')['binary'],A)
 assert lab.audit.proof is lab.proof
 from native22 import Proof
 # Isolated disposable workers. All three channels independently replay the same absolute shift.
 for name in ['proof','act_proof','boundary_proof']:
  channel=getattr(lab,name)
  assert channel.proc is None
  if name=='boundary_proof':
   channel.close();lab.boundary_proof=channel=Proof(exe,False)
  channel.exe=exe
  def validate(jobs,call=channel.check):
   cfg=polab.pc
   assert cfg.get('tx_key') is not None
   return call([dict(job,tx_at=cfg['tx_at']+cfg['tx_offset'],tx_key=cfg['tx_key'])for job in jobs])
  channel.check=validate
def nominate(x,kind):
 plans=defaultdict(list)
 plans[tuple(x['paid']['commit'])].append('P')
 for k,v in x['proposed'].items():plans[tuple(v['path'])].append(k)
 if kind=='head':
  choices=sorted(set(p[0]for p in plans))
  head=x['paid']['lead']
  other=next(h for h in choices if h!=head)
  return [([head],['lead']),([other],['replacement'])]
 return [(list(p),r)for p,r in plans.items()]
def sample(v):
 gc.disable()
 number,x,tape,lanes,domain=v;tag=x['tag'];i,j=x['i'],x['j']
 p=polab.base;f=p/'index'/f'{number}.gz'
 if f.exists():return read(f)
 assert len(tape)==x['at']
 b=tr.entry(i,j,'R3'if tag=='third'else 'AF')
 assert b['seed']==x['seed'];off=len(b['prefix'])
 z=[];prefix=tape;cut=x['at']
 for l in lanes:
  check(1e9)
  key=None if l<0 else salt(x,domain,l)
  for r,(plan,roles)in enumerate(nominate(x,domain)):
   dest=p/'raw'/str(number)/f'{l}-{r}.gz'
   config=tr.policy('P',False,tx_force=prefix+plan)
   if key!=None:config.update(tx_at=cut,tx_key=key,tx_offset=off)
   if dest.exists():
    rawrow=read(dest);assert rawrow['cfg']==config
    a=rawrow['record']
   else:
    a,c=tr.one(b,config)
    if a['verified']:
     w=a['world'];assert w['tape'][:cut+len(plan)]==prefix+plan
     assert w['por']['paid'][7][0]==cut+len(plan)
     h=w['tg'][cut]
     assert sig([h['b'],h['ids'],h['menu'],h['mask']])==x['public']
     assert all(not m.cut(v)for v in w['tg'][cut:cut+len(plan)-1])
     assert all(t['step']>=cut+len(plan)for t in w['search_log'])
     if key==None and 'P'in roles:
      old=read(tgpanel.getfile(tag,i,j,'P'))['record']['world']
      assert old['tape']==w['tape'] and old['settled']==w['settled'],(i,j,cut)
    put(dest,polab.encode(dict(record=a,count=c,cfg=config,offset=off,i=i,j=j,entry=b['hash'],seed=b['seed'],root=number,lane=l,plan=plan,roles=roles)),level=1)
   z.append([number,l,r,a['status'],bind(dest,p)])
 put(f,z)
 return z
def run(tag,domain='actual',workers='8',cert=''):
 p=Q/'paired'/tag;w=int(workers)
 if tag.startswith('test'):
  l=read(Q/'panel/pilot/options.gz')
  jobs=[l[0],next(a for a in l if a['at']>=5 and a['enc'].startswith('DECIM')),next(a for a in l if a['at']>=3 and a['enc'].startswith('KAISER'))]
  todo=list(enumerate(jobs));lanes=[0]if cert else [-1]
 else:
  req=read(Q/'local-lock.gz')
  assert bind(Q/'local-lock.gz',Q)==read(X/'local-summary.json')['plan']
  todo=[(i,req['cases'][i])for i in req[domain]];lanes=range(8)if domain=='key8' else range(32)if domain=='key32'else [-1]
  assert bool(cert)==(domain in ('key8','key32'))
 jobs=[]
 for n,x in todo:
  a=read(tgpanel.getfile(x['tag'],x['i'],x['j'],'P'))['record']
  jobs.append([n,x,a['world']['tape'][:x['at']],list(lanes),domain])
 if not p.exists():polab.prepare(p,'f2',dict(domain=domain,cert=cert,digest=sig(jobs)))
 else:assert read(p/'start.json')['desc']==dict(domain=domain,cert=cert,digest=sig(jobs))
 put(p/'cases.gz',jobs)
 total=[];t=clock()
 with ProcessPoolExecutor(w,initializer=init,initargs=(p,mp.Value('i',0),cert))as pool:
  for n,items in enumerate(pool.map(sample,jobs),1):
   total+=items
   if n%4==0 or n==len(jobs):
    check();progress('local committed paths',tag=tag,n=n,total=len(jobs),fights=len(total),seconds=clock()-t)
 put(p/'results.gz',total)
 print(now(),len(jobs),len(total),Counter(r[3] for r in total),round(clock()-t,2))
