"""Blind raw recheck of donor membership, menus, paired proof, billing and issued gates."""
from study import *
from work import get
from coverage import extract,paired
def obligation(a):
 w=a['world'];z=a['result'];p=a['proof']
 # proof jobs: settlement, trace, boundary. Count steps requested (prefix included).
 n=a['offset'];m=len(w['tape'])
 evidence=Counter(actualSuffix=m,basePrefix=n,trace=m+n,boundary=m+n,settlement=m+n)
 for source,rr in (('B',z['b_receipts']),('C',z['c_receipts']),('D',w['por']['additional'])):
  for r in rr:
   groups=r['samples']if source=='D'else[r['samples']]
   for g in groups:
    for v in g:
     evidence[source+'Transition']+=v['physical']
     if not v.get('failure'):
      assert v['verified'] and len(v['actions'])==v['physical']
      evidence[source+'Replay']+=v['physical']
      evidence[source+'ProofPrefix']+=n+r['step'];evidence[source+'Checks']+=1
  expected=p['extra']['passed']if source=='D'else p['counts'].get(source.lower()+'_passed',0)
  assert evidence[source+'Checks']==expected
 evidence['proofPhysical']=3*(m+n)+sum(evidence[k+suffix]for k in 'BCD'for suffix in ('Replay','ProofPrefix'))
 evidence['open']=sum(t['stats']['steps']for t in w['search_log'])
 evidence['playing']=evidence['open']+m+sum(evidence[k+'Transition']for k in 'BCD')
 evidence['charged']=evidence['playing']+n+evidence['proofPhysical']
 return evidence
def link(d,j,q):
 f=d['world']['settled'][j];w=q['world'];n=f['entry_step'];a,=w['settled'];p=q['proof'];t=p['trace'];s=p['settlement']
 assert q['seed']==d['seed']==w['world']==t['world']and q['offset']==n and s['status']=='verified'
 assert all(a[k]==f[k]for k in ('entry','before','enc','room','floor','boss'))
 assert all(a[k]==s[k]for k in ('entry','after','potions','hp','win','cs'))
 assert w['ov_fights'][0]['entry']==d['world']['ov_fights'][j]['entry']
 assert t['entries']==[[u['entry_step'],u['floor'],u['enc'],u['room'],u['boss'],u['entry']]for u in d['world']['settled'][:j+1]]
 assert t['actions']==[[v[0],v[1]]for z in d['world']['settled'][:j]for v in z['actions']]+[[n+b,i]for b,i,_ in a['actions']]
 assert s['actions']==[x[2]for x in a['actions']]
 return sig([d['seed'],d['world']['tape'][:n],w['audit_root_public']])
def draw(d):
 w=d['world'];key=sig(['POR3-uniform-all-P-root-v1',ZIPHASH,d['seed']])
 v=w['search_log'];ix=random.Random(int(key,16)).randrange(len(v));pos=v[ix]['step']
 hit=[(j,pos-f['entry_step'])for j,f in enumerate(w['settled'])if f['entry_step']<=pos<f['entry_step']+len(f['actions'])]
 (j,cut),=hit
 assert v[ix]['legal']>=1
 return [j,cut,ix,key,len(v)]
def same(d,q,s,p):
 j,cut,index,_,_=s;z=q['world'];w=d['world']
 tr=z['search_log'][0];old=w['search_log'][index]
 assert z['tape'][:cut]==[v[1]for v in w['settled'][j]['actions'][:cut]]
 assert cut==tr['step'] and position(old,w)==position(tr,z)
 if p:
  for k in ['options','stats','prefixes','actor','scores','chosen','has_reference','por_decision','first_override','chance_override']:
   assert tr.get(k)==old.get(k),(s,k)
  assert commit(tr,z)==commit(old,w)
def inspect(args):
 tag,i,seed,keys=args;gc.disable()
 root=tag=='roots';src='Droot'if root else 'Dfight'
 role='P'if root else donor(i)
 data=get(Q/'runs'/src,i,'source')
 assert data['seed']==seed and data['role']==role
 d,=data['data'];sample=draw(d) if d['verified']and root else None
 worlds=len(d['world']['settled'])if d['verified']else 0
 here={};links={};cost={};failure=[];digest={};proof=Counter()
 for k in keys:
  obj=get(Q/'runs'/tag,i,k);batch=obj['data']
  assert obj['seed']==seed and obj['arm']==k and obj['role']==role and obj['row']['sample']==sample
  assert len(batch)==(int(bool(sample))if root else worlds)
  bill=Counter();digest[k]=[]
  for j,(q,cfg)in enumerate(zip(batch,obj['configs'],strict=True)):
   if not q['verified']:failure.append([k,j,q['status']]);digest[k].append(None);continue
   win=q['world']['settled'][0];h=link(d,sample[0]if root else j,q)
   assert links.setdefault(j,h)==h
   if root:
    same(d,q,sample,k=='P');here[k]=extract(q)
    assert cfg['tx_force']==q['world']['tape'][:sample[1]]
   cost0=obligation(q);bill.update(cost0)
   proof.update(full=1,open=cost0['open'],events=len(q['world']['search_log']),tapes=q['world']['steps'])
   digest[k].append([win['entry'],win['hp']if win['win']else 0,int(win['win']),win['potions'],q['cpu'],cost0['open'],sig(q['world']['tape'])])
  cost[k]=bill
 pairs={}
 if root and 'P'in here:
  for k,z in here.items():
   pairs[k]=dict(i=i,j=sample[0],cut=sample[1],rank=sample[2],domain=sample[4],arm=k,**paired(here['P'],z))
 return dict(i=i,seed=seed,role=role,links=sig(links),failure=failure,cost=cost,pairs=pairs,digest=digest,proof=proof)
def bind(tag,lock,workers=6):
 start=clock();base=Q/'matched'/tag
 keys=lock['methods']['keys'];root=tag=='roots';role='root'if root else 'fight'
 n=lock['n']if root else lock['m']
 seeds=read(Q/'roster.gz')['worlds'][role];total=Counter();cost={k:Counter()for k in keys}
 failures=[];chunk=[];idx=0
 with ProcessPoolExecutor(workers)as pool:
  it=pool.map(inspect,[(tag,i,x['seed'],keys)for i,x in enumerate(seeds[:n])])
  for (i,y),m in zip(bands(tag),it,strict=True):
   assert i==m['i'] and y['P']['role']==m['role']
   for k in keys:
    a=y[k];assert a['seed']==m['seed'] and a['units']==len(m['digest'][k])
    for z,h in zip(a['rows'],m['digest'][k],strict=True):
     if h is None:assert not z['ok'];continue
     assert z['ok'] and [z['entry'],z['hp'],z['win'],z['potions'],round(z['cpu']*1e9),z['open'],z['tape']]==h
    cost[k].update(m['cost'][k])
   total.update(m['proof']);failures.extend([[i]+r for r in m['failure']])
   chunk.append(m)
   if len(chunk)==32 or i+1==n:
    check();progress('bind',tag=tag,done=i+1,n=n)
    put(base/f'{idx}.gz',chunk);idx+=1;chunk=[]
 report=read(Q/'review'/tag/'done.json');assert total['full']==report['check']['raw']and total['events']==report['check']['roots']
 assert total['open']==report['check']['actions']
 stats=dict(at=now(),seconds=clock()-start,tag=tag,count=idx,n=n,failures=failures,total=total,cost=cost)
 put(base/'done.json',stats);print(tag,now(),idx,total,len(failures))
def matchrows(tag):
 p=Q/'matched'/tag
 for i in range(read(p/'done.json')['count']):yield from read(p/f'{i}.gz')
