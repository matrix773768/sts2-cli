"""Single unfinished encounter in a verified P ActionLimit donor.
Preserve the original uniform index, physical prefix, source receipts and search configuration.
This adapter never imputes a settlement or takes a result as a label."""
from work import *
from bind3 import obligation,extract,paired
def same(d,q,s,p):
 j,cut,index,_,_=s;z=q['world'];w=d['world']
 tr=z['search_log'][0];old=w['search_log'][index]
 assert z['tape'][:cut]==w['tape'][335:335+cut]
 assert cut==tr['step'] and position(old,w)==position(tr,z)
 if p:
  for k in ['options','stats','prefixes','actor','scores','chosen','has_reference','por_decision','first_override','chance_override']:
   assert tr.get(k)==old.get(k),(s,k)
  assert commit(tr,z)==commit(old,w)

def tail():
 a=get(Q/'runs/Droot',427,'source')['data'][0]
 assert a['verified']and a['status']=='ActionLimit'and a['verification']=='FULL'
 w=a['world'];e=w['ov_fights'][-1];n=e['step'];f=w['settled'];pub={x['step']:x['board']for x in w['por']['public']}
 assert len(f)==14 and len(w['ov_fights'])==15 and n==335
 def before(b):return [b['max_hp'],b['gold'],b['relics'],b['potions']]
 for v in f:
  bd=pub[v['entry_step']]
  assert v['entry']==bd['hp'] and v['before']==before(bd)
 _,_,k,h=rootsel(a);pos=w['search_log'][k]['step'];idx=len(f)
 assert pos==369 and k==131 and e['room']=='Normal'
 bd=pub[n];prefix=w['tape'][:n]
 expected=dict(act=e['entry']['act'],enc=e['enc'],floor=e['floor'],room=e['room'],boss=0,entry=bd['hp'],before=before(bd),entry_step=n)
 b=dict(expected,seed=a['seed'],public=e['entry'],prefix=prefix,expected=expected,idx=idx,hash=sig([a['seed'],prefix]))
 return a,b,w['tape'][n:pos],[idx,pos-n,k,h,len(w['search_log'])]
def record(v):
 i,s,key,base,configs,h=v
 if base!='dev':
  # Between transactions only. Charge pauses to wall time and Windows Job.
  work.turn=getattr(work,'turn',0)+1
  if work.turn%8==0:gc.collect()
 p=polab.base;out=pathix(p,i,key);f=pathof(p,i,key)
 if out.exists():
  r=read(out);assert r['plan']==h and fh(f)==r['digest'];return r
 if paused():return
 check()
 if f.exists(): # Finish an atomic transaction after a safe pause.
  d=unpack(f);assert d['i']==i and d['plan']==h and d['seed']==s and d['arm']==key
  r=d['row']|dict(digest=fh(f),size=f.stat().st_size,raw=None,compress=None,recovered=True);put(out,r);return r
 start=clock();natural=base in ('root','fight')
 role=('P'if base=='root'else donor(i))if natural else None
 c=configs[role if natural else key]
 todo=[];sample=None
 if natural:todo=[(None,c)]
 else:
  assert i==427 and base=='Droot'
  a,b,force,sample=tail();role='P'
  assert a['seed']==s
  todo=[(b,dict(c,tx_force=force))]
 restore=clock()-start
 entries=[];n=0;ct=Counter();pack=[];warm=clock()
 for b,cfg in todo:
  check()
  try:q=polab.full(s,cfg) if natural else poentry.battle(b,cfg)
  except RuntimeError:
   reason=traceback.format_exc()
   if not polab.detach(reason):raise
   q=dict(verified=False,status='native',seed=s,exception=reason,offset=len(b['prefix'])if b else 0)
  assert 'world'in q and not q['world']['por']['counts'][0]
  same(a,q,sample,key=='P')
  assert q['world']['ov_fights'][0]['entry']==b['public']
  entries.append(q)
  if q['verified']:
   w=q['world'];m=w['settled']
   assert q['verification']=='FULL'and w['world']==s
   if cfg['mode']==2:assert w['por']['counts'][0]==0
   if not natural:
    assert w['audit_root_public']['board']['hp']==b['entry'] and m[0]['entry']==b['entry']
    if sample:assert w['search_log'][0]['step']==sample[1]
   n+=len(m)
   ct.update(ok=1,roots=len(w['search_log']),steps=w['steps'],cpu=q['cpu'],open=q['result']['search_steps'])
   pack.append([q['status'],sig(w['tape']),m[-1]['hp']if m else None,sum(t['potions']for t in m),len(w['search_log']),q['cpu']])
  else:
   assert q['status']=='ActionLimit' and q['world']['steps']+len(b['prefix'])==2500
   ct['bad']+=1;pack.append([q['status']])
 measured=clock()-warm
 summary=dict(i=i,seed=s,plan=h,arm=key,role=role,base=base,sample=sample,counts=ct,units=len(entries),fights=n,restore=restore,
    compute=measured,observer=sig(pack),pid=os.getpid(),slot=polab.slot)
 obj=dict(i=i,seed=s,plan=h,arm=key,role=role,data=entries,configs=[arg for _,arg in todo],row=summary)
 tick=clock()
 dig,size,rawsize=dump(f,obj)
 r=summary|dict(digest=dig,size=size,raw=rawsize,compress=clock()-tick)
 put(out,r);return r

def inspect_tail(i):
 a,b,u,s=tail();proof=Counter();failure=[];here={};digest={};cost={};links={}
 d=Q/'runs/roots';plan=read(d/'plan.json')
 assert i==427
 for k in plan['names']:
  obj=get(d,i,k);q,=obj['data'];cfg,=obj['configs']
  assert obj['row']['sample']==s and cfg==dict(plan['cfgs'][k],tx_force=u)
  assert obj['seed']==a['seed']==q['seed'] and obj['plan']==fh(d/'plan.json')
  same(a,q,s,k=='P')
  w=q['world'];assert w['ov_fights'][0]['entry']==b['public'] and w['tape'][:len(u)]==u
  assert w['audit_root_public']['board']==next(r['board']for r in a['world']['por']['public']if r['step']==335)
  if not q['verified']:
   assert q['status']=='ActionLimit' and w['steps']+335==2500
   failure.append([k,0,q['status']]);digest[k]=[None];cost[k]={};continue
  checkall(q,cfg,True);h=obligation(q);cost[k]=h;f,=w['settled']
  assert q['offset']==335 and f['before']==b['before'] and f['entry']==b['entry']
  assert q['proof']['trace']['entries'][-1]==[335,b['floor'],b['enc'],b['room'],b['boss'],b['entry']]
  assert q['proof']['settlement']['actions']==[x[2]for x in f['actions']]
  assert links.setdefault(0,sig(w['audit_root_public']))==sig(w['audit_root_public'])
  digest[k]=[[f['entry'],f['hp']if f['win']else 0,int(f['win']),f['potions'],q['cpu'],h['open'],sig(w['tape'])]]
  proof.update(full=1,open=h['open'],events=len(w['search_log']),tapes=w['steps'])
  here[k]=extract(q)
 pairs={k:dict(i=i,j=s[0],cut=s[1],rank=s[2],domain=s[4],arm=k,**paired(here['P'],z))for k,z in here.items()}if 'P'in here else {}
 return dict(i=i,seed=a['seed'],role='P',links=sig(links),failure=failure,cost=cost,pairs=pairs,digest=digest,proof=proof)
def run(*args):
 p=Q/'runs/roots';plan=read(p/'plan.json');h=fh(p/'plan.json');lock=read(X/'protocol.json')
 assert fh(Q/'protocol.json')==plan['protocol']==fh(X/'protocol.json')
 assert fh(Q/'build/a2/por.exe')==plan['bin']==lock['binary']
 for k,v in lock['code'].items():assert fh(HERE/k)==v
 a,b,force,sample=tail();cfg=plan['cfgs'];assert plan['seeds'][427]==a['seed']
 pre=dict(plan=h,index=427,reason='source reached 2500 during selected encounter; use observed entry instead of previous settled fight',
   sample=sample,source=fh(pathof(Q/'runs/Droot',427,'source')),script=fh(HERE/'chain.py'),beforeProbe=14,entry=b['entry'],prefix=335,
   action='only existing three arms, same exact request with actual forced prefix. Any unresolved FULL is missing; no replacement, no outcome substitution.')
 assert fh(HERE/'chain_v0.py')==read(p/'partial-entrance.json')['script']
 put(p/'partial-entrance-v2.json',pre)
 start=clock()
 with ProcessPoolExecutor(1,initializer=proc,initargs=(p,mp.Value('i',0)))as pool:
  rows=list(pool.map(record,[(427,a['seed'],k,'Droot',cfg,h)for k in plan['names']]))
 proof=inspect_tail(427)
 put(p/'partial-receipt.json',dict(at=now(),done=len(rows),seconds=clock()-start,sample=sample,failed=proof['failure']))
 print(now(),len(rows),len(proof['failure']))
