"""Development evidence and diagnostics only. History, common supports, and admission accounting."""
from pobase import *
import tgmetrics as m,tgpanel,tgstats,statistics
avg=statistics.fmean
def exposure():
 import census
 # Keep preliminary end-turn break in its own frozen files. Publish physical round re-count.
 census.X=X/'recount'
 census.run()
def summarize(tag,rows):
 out=Counter()
 out['n']=len(rows)
 for a in rows:
  for k in 'size terminal priced narrow double returning wide window kill winning topShift anyC onlyC'.split():out[k]+=a[k]
  out['topShiftC']+=a['onlyC']*a['topShift']
 denom=out['onlyC']
 assert denom>0
 s=[]
 for k in ('P','F','F1','P@384','fit0','fit1','return','broad0','broad1'):
  x=dict(tag=tag,policy=k,roots=len(rows),size=sum(a[k+'size'] for a in rows),wins=out['winning'],
   won=sum(a.get(k+'win',0) for a in rows),bestHP=sum(a.get(k+'hpMatch',0)for a in rows),C=denom,topSplit=out['topShiftC'])
  gaps=[a[k+'gap'] for a in rows if a.get(k+'gap')!=None]
  x['noC']=denom-len(gaps);x['meanGap']=avg(gaps);x['maxGap']=max(gaps)
  for t in (0.001,.25,1,3):
   x['near'+str(t)]=sum(a.get(k+str(t),0) for a in rows)
   x['replace'+str(t)]=sum(a.get(k+'split'+str(t),0) for a in rows)
  s.append(x)
 return dict(out),s
def compare(block):
 seq=[('P','F'),('P','F1'),('P','P@384')]
 vals=defaultdict(Counter);types=defaultdict(Counter);samples=defaultdict(list)
 for label in block:
  for t,i,j,k,q in read(Q/'panel'/label/'diverge.gz'):
   d=types[k];d['diverged']+=1;d[q['kind']]+=1;d['later']+=int(q['step']>0)
   d['earlierPlan']+=int(q['commit']!=None and q['commit']<q['step'])
   d['information']+=int(q['reveal'])
  v=read(Q/'trials'/label/'start.json')['desc']
  for _,i,js,_,arms,_ in v:
   for j in js:
    heads={k:read(tgpanel.getfile(label,i,j,k))['record']['world']for k in arms}
    for _,k in seq:
     u,w=heads['P'],heads[k];d=vals[k]
     d['entry']+=1
     old={h['step']:h for h in u['search_log']};new={h['step']:h for h in w['search_log']}
     for at,h in old.items():
      if at not in new or w['tape'][:at]!=u['tape'][:at]:continue
      z=new[at];b=u['tg'][at];bh=h['target']['root']['n']
      assert b['ids']==w['tg'][at]['ids']and b['b']==w['tg'][at]['b']
      if len([e for e in b['b']['enemies']if e['hp']>0])<2:continue
      d['common']+=1
      p=m.decision(u,h);n=m.decision(w,z)
      ref={tuple(o['actions'])for o in h['options']};alt={tuple(o['actions'])for o in z['options']}
      d.update(dict(original=len(ref),new=len(alt-ref),lost=len(ref-alt),retained=len(ref&alt)))
      if p['commit']==n['commit']:continue
      d['changed']+=1;roles={}
      def inspect(y,other,base,declared):
       t=tuple(y['commit']);leaf=next((j0 for j0,o in enumerate(other['options'])if tuple(o['actions'])==t),None)
       if t[0]not in other['order']:return 'root constraint'
       if declared is not None and y['selected']!=None and base['target']['labels'][y['selected']]['n']['used']>declared:return 'path constraint'
       if leaf is None:
        return 'direct price/replan' if y['selected']==None else 'not listed'
       if 'co'in other and other['co'].get('local')and other['co']['local'][0]==leaf and other['co']['local'][1]!=leaf:return 'H/F'
       if other.get('por_replaced')==leaf or 'chance_override'in other or 'first_override'in other:return 'quote'
       if other.get('chosen')!=None:return 'C/terminal'
       return 'eligibility/replan'
      d['lostP / '+inspect(p,z,h,{'F':0,'F1':1}.get(k))]+=1
      d['missedByP / '+inspect(n,h,z,None)]+=1
      if len(samples[k])<3:samples[k].append([t,i,j,at,p['commit'],n['commit']])
  check()
 return dict(common=dict(vals),physical=dict(types),examples=dict(samples))
def assignment():
 p=Q/'trials/assign';ledger=[];counts=Counter()
 for _,i,js,_,arms,_ in read(p/'start.json')['desc']:
  for j in js:
   u={k:read(tgpanel.getfile('assign',i,j,k))['record']['world']for k in arms}
   b=u['F1'];q=b['tg'][0]
   actions=[m.action(q,k) for k in range(len(q['menu']))if k!=q['mask']]
   mask={int(a['target']) for a in actions if a['kind']=='ordinary'and len(a['legal'])>=2}
   hp=b['settled'][0]['hp'];vs=u['S'];s=vs['settled'][0]
   r0=b['search_log'][0];s0=vs['search_log'][0]
   assert s0['actor']==r0['actor'] and s0['step']==r0['step']==0
   choices={};main={}
   for h,w in u.items():
    t=w['search_log'][0];e=w['settled'][0]
    assert w['tg'][0]['ids']==q['ids']and w['tg'][0]['b']==q['b'] and w['tg'][0]['menu']==q['menu']
    targets=set();proposed=set()
    for path,card,uid,valid,kind,ordinary,*rest in t['target']['edges']:
     if len(path)==1 and ordinary:targets.add(uid)
    for choice in tgpanel.refs(h,t):
     if choice['first']!=None:proposed.add(choice['first'])
    first=None
    for r in w['tg'][:len(m.decision(w,t)['commit'])]:
     a=m.action(r)
     if a['kind']=='ordinary':first=int(a['target']);break
    uid=None
    if h.startswith('T'):
     pos=int(h[1:])
     if pos>=len(q['ids'][1])or q['ids'][1][pos]not in mask:continue
     uid=q['ids'][1][pos];choices[uid]=e['hp']
     counts['fixed']+=1
     counts['bound']+=int(first==uid)
     counts['unbound']+=int(first==None)
     counts['forcedOrAlternate']+=int(first!=None and first!=uid)
    else:main[h]=(len(targets),len(proposed))
    ledger.append(dict(i=i,j=j,arm=h,mask=len(mask),uid=uid,actual=first,generated=len(targets),listed=len(proposed),ordinary=int(first!=None),
     slot=sig(m.decision(w,t)['commit']),hp=e['hp'],win=e['win'],legal=t['legal'],roots=t['stats']['root_tried'],price=m.code(t)))
   counts['n']+=1;counts['S_order']+=int(s0['order']!=r0['order'])
   counts['S_commit']+=int(m.decision(vs,s0)['commit']!=m.decision(b,r0)['commit'])
   counts['S_tape']+=int(b['tape']!=vs['tape']);counts['S_net']+=int(s['win'])-int(b['settled'][0]['win'])
   counts['S_hp']+=s['hp']-hp
   if len(choices)>1:
    counts['multi']+=1;counts['spread']+=max(choices.values())-min(choices.values());counts['varied']+=int(len(set(choices.values()))>1)
    counts['better']+=int(max(choices.values())>hp);counts['worse']+=int(min(choices.values())<hp)
    for k,(x,y)in main.items():counts[k+'gen']+=x;counts[k+'listed']+=y
 table(X/'allocation.csv',ledger)
 return counts
def run(which='analysis'):
 if which=='exposure':return exposure()
 allrows=[];stats={};rows=[];tags=['pilot','extra','mechanisms']
 for k in tags:
  a=read(Q/'panel'/k/'union.gz');allrows+=a
  stats[k],h=summarize(k,a);rows+=h
 stats['all'],h=summarize('all',allrows);rows+=h
 stats['first'],h=summarize('first',[a for a in allrows if not a['at']]);rows+=h
 table(X/'coverage.csv',rows)
 q=assignment();put(X/'allocation.json',q)
 put(X/'union.json',stats);put(X/'admission.json',compare(tags))
 print(now(),stats['all'],q)
