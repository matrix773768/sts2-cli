"""Natural prefix branch. The chosen encounter alone changes, never the acquisition policy."""
from pobase import *
import polab as lab
def encounter(a,i):
 w=a['world'];f=w['settled'][i];e=w['ov_fights'][i]
 start=f['entry_step']
 assert e['step']==start and f['enc']==e['enc']
 return dict(seed=a['seed'],act=e['entry']['act'],enc=f['enc'],floor=f['floor'],room=f['room'],boss=f['boss'],entry=f['entry'],
    public=e['entry'],prefix=w['tape'][:start],expected=f,idx=i,hash=sig([a['seed'],w['tape'][:start]]))
def battle(b,cfg):
 from act2_proof import conditional_proof
 live=lab.live;nv=live.nv;engine=nv.LAB;lab.pc=cfg
 seed=b['seed'];prefix=b['prefix'];orig=b['expected'];n=len(prefix)
 live.paired.select(live.W);engine.co=('ALL',96,live.TAG);engine.extract={}
 engine.arm='L';engine.od_inputs=[];engine.od_cost=0
 if cfg.get('identity'):
  import poidentity
  engine.co=poidentity.hard(cfg,live.TAG)
 j=nv.fight_job(seed,prefix,orig)|dict(act=b['act'])
 # Request full B/C with the natural offset. Restore the prefix through the native binding gate.
 q=dict(j,task='A',outer_query=dict(tp8_natural=True,prefix=prefix),por_entry=True,act2_run=True,
          act2_chance=True,record=True,extended=True,audit_root_public=True,ov_record=True)
 del q['prefix']
 t=clock();cpu=live.arena.cpu()
 w,r=engine.run(q,'B2-NBC')
 wall=clock()-t;policy=engine.policy_ns
 if cfg.get('identity'):poidentity.check(w,cfg)
 assert w['por']['mode']==cfg['mode'] and not r['invalid']
 assert w['steps']==len(w['tape']) and w['world']==seed
 assert w['audit_root_public']['board']['hp']==b['entry']
 assert w['audit_root_public']['deck']==b['public']['deck']
 ent,=w['ov_fights']
 assert ent['entry']==b['public']and ent['step']==0
 if w['status']=='Truncated':
  assert n+w['steps']==2500
  return dict(world=w,result=r,status='ActionLimit',seed=seed,verified=False,verification='unresolved')
 assert w['status']in ('BattleVictory','Boss1Clear','Boss2Clear','Death'),w['status']
 f,=w['settled']
 assert f['entry_step']==0 and [x[1]for x in f['actions']]==w['tape']
 assert all(f[k]==b[k]for k in ('floor','enc','room','boss','entry'))
 assert f['before']==orig['before']
 proof=nv.actual_fight_proof(j,f,engine.proof)
 # Same Step schedule as a whole run. Only lift the coordinates, no change to keys or quotes.
 full=prefix+w['tape']
 data={}
 for key in ['b_receipts','c_receipts']:
  data[key]=[dict(z,step=z['step']+n,entry=z['entry']+n)for z in r[key]]
 lifted=dict(tape=full,search_log=[dict(z,step=z['step']+n)for z in w['search_log']],ov_fights=[dict(ent,step=n)])
 audit=dict(entries=[[n,f['floor'],f['enc'],f['room'],f['boss'],f['entry']]])
 counts,times=conditional_proof(engine,seed,lifted,data,audit,lambda *a:True)
 tape,=engine.act_proof.check([dict(seed=seed,native_tape=full)])
 assert tape['entries'][-1:]==audit['entries'] and tape['settlements'][-1]==[len(full)-1,f['hp']]
 assert [x for x in tape['actions']if x[0]>=n]==[[a+n,i]for a,i,_ in f['actions']]
 end,=engine.boundary_proof.check([dict(seed=seed,act2_replay=full)])
 assert end['steps']==len(full)and end['end']==w['ov_end']and end['death']==(w['status']=='Death')
 import poextra
 extra=poextra.certify(live,w,prefix)
 return dict(world=w,result=r,status=w['status'],seed=seed,verified=True,verification='FULL',offset=n,
      lanes=dict(engine.calls),cpu=live.arena.cpu()-cpu,service_s=clock()-t,wall=wall,policy_ns=policy,od_ns=0,
      proof=dict(actual=True,extra=extra,outside=True,settlement=proof,counts=counts,trace=tape,**times,boundary=end))
def parity(a,i,x):
 w=a['world'];old=w['settled'][i];root=x['world'];new,=root['settled']
 n=old['entry_step']
 for k in ['entry','before','after','hp','win','potions','room','boss','enc','floor']:assert new[k]==old[k],k
 assert old['actions']==[[j+n,c,txt]for j,c,txt in new['actions']]
 assert old['cs']==[[j+n,bd] for j,bd in new['cs']]
 prior=[z for z in w['search_log']if n<=z['step']<n+len(old['actions'])]
 for z,y in zip(prior,root['search_log'],strict=True):
  assert z['step']==n+y['step']
  for k in set(z)|set(y):
   if k not in ('generation_ns','step'):assert z[k]==y[k],(k,z['step'])
 for kind in 'bc':
  k=kind+'_receipts'
  left=[v for v in a['result'][k]if v['entry']==n];right=x['result'][k]
  for l,r in zip(left,right,strict=True):
   assert l['step']==r['step']+n
   for key in ['applied','chosen','quote','estimates','actor','path']:
    assert l.get(key)==r.get(key),key
   for t,b in zip(l['samples'],r['samples'],strict=True):
    for term in set(t)|set(b):
     if term!='native_profile':assert t[term]==b[term],term
 def rec(u,offset):
  from porows import slim
  return dict(slim(u,['price_sec']),step=u['step']+offset,entry=u['entry']+offset,
    samples=[[slim(y,['native_profile'])for y in v]for v in u['samples']])
 assert [rec(i,0)for i in w['por'].get('additional',[])if i['entry']==n]==[rec(i,n)for i in root['por'].get('additional',[])]
 return True
def test(args):
 path,p,i=args
 a=read(p);ent=encounter(a,i)
 out=[]
 for m in (0,2):
  x=battle(ent,dict(mode=m,trace=True,variant=2 if m else 0,dose=2 if m else 0))
  if not m:parity(a,i,x)
  f=x['world']['settled'][0]
  key=path/f"{a['seed']}-{i}-{m}.gz"
  put(key,lab.encode(x),level=1)
  out.append((m,f['enc'],f['hp'],x['world']['por']['counts'],x['proof']['counts']))
 return out
def run(tag,build):
 assert tag.isalnum()
 path=Q/'entry'/tag;traces=sorted((Q/'smoke/trace').glob('*-0.gz'))
 args=[];seen=set()
 for p in traces:
  a=read(p)
  for i,f in enumerate(a['world']['settled']):
   k=(a['world']['ov_fights'][i]['entry']['act'],f['room'])
   if k not in seen:args.append((path,p,i));seen.add(k)
 lab.prepare(path,build,dict(kinds=sorted(seen),origins=[(p.name,i)for _,p,i in args]))
 with ProcessPoolExecutor(2,initializer=lab.boot,initargs=(path,))as pool:
  results=list(pool.map(test,args))
 put(path/'done.json',results)
 print(len(results),[x[1][:4]for x in results])
