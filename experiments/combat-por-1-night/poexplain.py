"""Retrospective, nonselective outcome and resource audit on the same fixed evidence."""
from pobase import *
from statistics import fmean
import numpy as np
def groups():
 protocol=read(X/'protocol.json')
 d={};combat=[]
 for t in protocol['steps']:
  tag=t['tag']
  if tag.startswith('Donor'):continue
  src=Q/'journey'/tag;done=read(src/'done.json')
  rows=[r for v in done['chunks']for r in read(resolve(v,src))]
  assert len(rows)==done['records']
  if tag.startswith('Battle'):combat.extend(rows)
  else:
   for a in rows:
    k=(a['seed'],a['arm']);assert k not in d;d[k]=a
 return d,combat
def ci(rows,a,b,ratio=False):
 # Independent count-weight implementation. Sum rows within an original ancestor
 # then multiply by the multiplicity of each resampled ancestor.
 keys=sorted(set(t['seed']for t in rows));lens=Counter();g=Counter()
 for t in rows:
  s=t['seed'];lens[s]+=1;g[s]+=t[a]-(t[b]if b else 0)
 n=len(keys);rng=np.random.default_rng(261224)
 num=np.array([g[k]for k in keys],dtype='int64')
 den=np.array([lens[k]for k in keys],dtype='int64')
 rates=[]
 for i in range(9999):
  weights=np.bincount(rng.integers(n,size=n),minlength=n)
  rates.append(float((num@weights)/(den@weights)))
 rates.sort()
 q=lambda i:rates[i]+(rates[i+1]-rates[i])*(.95 if i==249 else .05)
 # 0.025*9998=249.95; 0.975*9998=9748.05.
 return [round(float(y),6)for y in [num.sum()/den.sum(),q(249),q(9748)]]
def summarize(pool):
 r=[t for t in pool if not t['unresolved']]
 return dict(n=len(pool),ok=len(r),unresolved=len(pool)-len(r),a1entry=sum(a['entry1']for a in r),a1clear=sum(a['clear1']for a in r),
       a2entry=sum(a['entry2']for a in r),a2clear=sum(a['clear2']for a in r),act2=sum(a['act1']for a in r),wins=sum(a['win']for a in r),
       hp=fmean(a['hp']for a in r),steps=sum(a['steps']for a in r),fights=sum(a['rooms']for a in r),
       used=sum(a['potions']for a in r),cap=sum(a['cap']for a in r))
def summary(pair,field):
 x=[(a[field],b[field])for a,b in pair]
 return [sum(l for l,t in x),sum(t for l,t in x),sum(l and t for l,t in x),sum(l<t for l,t in x),sum(l>t for l,t in x)]
def show(R):
 d,combat=groups();buckets=defaultdict(list);p=read(X/'protocol.json')
 for (seed,k),r in d.items():buckets[k].append(r)
 natural=[];paired=[];boss=[];caps=[];missing=[];counters=[];moves=[];eids=[]
 observed={};tables=read(X/'tables/reader-sums.json')['natural']
 for k in p['armOrder']:
  a=buckets[k];s=summarize(a);observed[k]=s
  main=next(o for o in R['results']if o['panel']=='natural'and o['arm']==k)
  assert s['n']==p['n']and s['wins']==main['wins']==s['a2clear']
  assert s['ok']==main['proved']and s['steps']==tables[k]['realSteps']and s['used']==tables[k]['drinks']
  natural.append(dict(arm=k,**s));terms=Counter()
  for v in a:
   if v['unresolved']:missing.append(v);continue
   terms.update(v['counters'])
   if v['cap']:caps.append({i:y for i,y in v.items()if i!='counters'})
  assert terms['free_n']==main['reactive']and terms['contest_n']==main['contest']
  assert terms['contest_changed']==main['contestsChanged']
  counters.append(dict(arm=k,**terms))
  if k=='L':continue
  pairs=[(d[v['seed'],'L'],v)for v in a if not(v['unresolved']or d[v['seed'],'L']['unresolved'])]
  for flag in ['entry1','clear1','entry2','win']:
   g=summary(pairs,flag)
   paired.append(dict(arm=k,event=flag,paired=len(pairs),reference=g[0],treatment=g[1],both=g[2],added=g[3],lost=g[4],net=g[3]-g[4]))
  for act in ['1','2']:
   z=[(a,b)for a,b in pairs if 'in'+act in a and 'in'+act in b]
   for y in [z,[(a,b)for a,b in z if a['boss'+act]==b['boss'+act]]]:
    boss.append(dict(arm=k,act=act,filter='both'if y is z else'same boss',n=len(y),preL=fmean(a['pre'+act]for a,b in y),preAlt=fmean(b['pre'+act]for a,b in y),
       triggeredL=sum(a['pre'+act]!=a['in'+act]for a,b in y),triggeredAlt=sum(b['pre'+act]!=b['in'+act]for a,b in y),hpL=fmean(a['in'+act]for a,b in y),
       hpAlt=fmean(b['in'+act]for a,b in y),potionL=fmean(a['drugs'+act]for a,b in y),potionAlt=fmean(b['drugs'+act]for a,b in y),
       clearL=sum(a['clear'+act]for a,b in y),clearAlt=sum(b['clear'+act]for a,b in y)))
 a=buckets['Wide']
 allpairs=[dict(seed=v['seed'],base=d[v['seed'],'L'].get('win',0),alt=v.get('win',0))for v in a]
 assert len(set((v['seed'],v['idx'])for v in combat))==len(combat)
 z=[(r['act'],r['room'])for r in combat if r['L']=='same']
 for key in ['Wide','L','root']:
  for val in sorted(set(t[key]for t in combat)):
   part=[t for t in combat if t[key]==val]
   moves.append(dict(by=key,label=val,total=len(part),sumHP=sum(a['hp']for a in part),meanHP=fmean(a['hp']for a in part),
       extraWins=sum(a['won']>0 for a in part),lostWins=sum(a['won']<0 for a in part),diffPotions=sum(a['pot']for a in part)))
 for dir in [1,-1]:
  for k in ['plan','D','B','contest','base','C']:
   g=[t for t in combat if t['won']==dir and t['Wide']==k]
   if g:eids.append(max(g,key=lambda v:v['hp']*dir))
 def main(panel):
  return next(t for t in R['paired']if t['panel']==panel and t['arm']=='Wide'and t['reference']=='L'and t['part']=='all')
 cc=main('combat');nn=main('natural')
 combatHP=ci(combat,'hp',None);worldWin=ci(allpairs,'alt','base')
 assert len(combat)==cc['proved'] and len(allpairs)==nn['pairs']
 assert sum(t['won']>0 for t in combat)==cc['added']and sum(t['won']<0 for t in combat)==cc['lost']
 assert combatHP==[cc['hp'],cc['hp_lo'],cc['hp_hi']]
 assert worldWin==[round(nn['allRate'],6),nn['itt_lo'],nn['itt_hi']]
 return dict(natural=natural,milestones=paired,boss=boss,events=counters,divergence=moves,selected=eids,caps=caps,unresolved=missing,
   independent=dict(combat= combatHP,natural=worldWin,draws=9999,completeCombat=len(combat),worldAssigned=len(allpairs)))
def main():
 r=show(read(X/'results.json'))
 if not ARC:
  put(X/'secondary.json',r)
  for k,v in r.items():
   if isinstance(v,list)and v:table(X/'tables'/('detail-'+k+'.csv'),v)
 else:assert r==read(X/'secondary.json')
 print(now(),r['independent']);print(r['natural']);print(r['milestones'][:4]);print(r['boss'][:4]);print(r['events'][1])
if __name__=='__main__':main()
