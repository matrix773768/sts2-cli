"""Independent entry, tape and native reward receipt check plus paired dose estimators."""
from base2 import *
from rproof2 import root
from rmetrics2 import reassemble_plan
K='stack'
def review():
 from brpanel import query
 from legacy2 import score
 import bv
 c=lock('stack-admit');v=lock('stack-check')['rows']
 assert c['source']==fh(X/'stack-check.json')and len(c['admit'])==len(v)
 rows=[];cost=Counter();cases=[];picked=[];seen=set();out=[];t=time.monotonic()
 for i,((ix,h,j,num),receipt)in enumerate(zip(v,c['admit'],strict=True)):
  if i%48==0:guard()
  d,obs,n,keys,m=reassemble_plan(K,i)
  p=unbind(receipt);assert p['file']==bind(root(K,i,'tasks'))
  z=d['summary'];q=z['source'];a=z['donor'];view=z['view']
  assert q['seq']==a['seq']and q['seed']!=a['seed']
  w=read(root(K,i));b=read(root(K,i,'proof'))
  cost.update(fights=n,b=b['counts'].get('b',0),c=b['counts'].get('c',0),cpu=w['cpu'])
  meta=dict(pos=i,pair=q['seq'],act=view['pre']['act'],seed=q['seed'],donor=a['seed'],own=q['copy'],card=q['name'],T=q['menu'][q['t']],A=q['menu'][q['a']],U=z['U'],boss=view['pre']['boss'],proof=b['ref']['hash'],excluded=p.get('exclude')or'')
  if not n:
   assert meta['excluded']and not d['groups'];rows.append(meta);continue
  assert keys=={tuple(pair('dev',j+k))for k in range(num)} and seen.isdisjoint(keys);seen.update(keys)
  assert n==num*(6 if num==4 else 8)
  assert len(d['groups'])==1 and not meta['excluded']
  names=[r['name']for r in d['groups'][0]['styles']]
  base=view['pre'];decks={}
  for r in d['groups'][0]['styles']:
   spec=r['base'];assert spec['origin']==q['seed'] and spec['rp6']['donor']==a['seed']
   x,y=spec['rp6']['items'];assert x['step']==q['step']and y['step']==a['step']
   assert x['gap']==[] and len(y['gap'])==y['step']and r['state']['hp']==base['hp']
   decks[r['name']]=r['state']['deck']
  for key in ['t','a']:
   k=q[key];add=view['states'][k]['deck'][len(base['deck']):]
   assert decks['0'+key]==base['deck']+add
   assert decks['t'+key]==view['states'][q['t']]['deck']+add
   assert decks['u'+key][:-len(add)if add else None][:-1]==base['deck']
  assert len(decks['tt'])==len(base['deck'])+2 and decks['tt'][-1]==decks['tt'][-2]
  for r,xp in zip(w['rows'],p['receipts'],strict=True):
   assert xp[:3]==[r['req'],r['initial'],r['board']]and r['opening']==xp[4]
   cost['deaths']+=int(not r['win']);cost['change_at_entry']+=int(r['opening']!=r['hp']);cost['potion_count']+=r['spent']
  def wins(name):return np.array([1-obs[0,k,name][1]for k in range(num)])
  def net(name):return np.array([obs[0,k,name][0]for k in range(num)])
  fp=U/'race/replicate'/f"{q['seed']}-L.gz";assert fh(fp)==q['hash']
  original=query(read(fp),q['step']);assert sig(original)==q['pre']
  for tag in ['0','t','u']:
   T=tag+'t';A=tag+'a';m1=wins(T);m2=wins(A)
   cost['both_dead']+=int(((m1+m2)==0).sum());cost['same_net']+=int((net(T)==net(A)).sum())
   meta[tag+'T']=m1.sum();meta[tag+'A']=m2.sum();meta['gain'+tag]=(m1-m2).mean()
   # Change only the current deck and projected deck prefixes, keeping skip last.
   v0=original['public'];d0=original['decision'];new=decks[T][:-1]
   choices=[]
   for act in d0['candidates']:
    s=act['projection']
    choices.append(dict(act,projection=dict(s,deck=new+s['deck'][len(v0['deck']):])))
   updated=dict(original,public=dict(v0,deck=new),decision=dict(d0,candidates=choices))
   prob=score(updated);lp=lambda k:math.log(max(1.e-7,prob[k])/max(1.e-7,1-prob[k]))
   meta['score'+tag]=lp(q['t'])-lp(q['a'])
   if tag=='0':assert int(prob.argmax())==q['pick']
  for h0 in ['0','u']:
   meta[h0+'minusT']=meta['gain'+h0]-meta['gaint']
   meta[h0+'scoreMinusT']=meta['score'+h0]-meta['scoret']
  if num==4:rows.append(meta)
  else:
   cases.append(meta)
   for name in names:
    v1=wins(name);v2=wins('0a')
    out.append(dict(seed=q['seed'],action=name,wins=sum(v1),saved=int(sum(v1>v2)),lost=int(sum(v1<v2)),n=num,vs_skip=(v1-v2).mean(),signs=''.join(str(i)for i in v1)))
  if i%96==95:update('stack-review',i+1,len(v),t)
 assert len(rows)==432 and len(cases)==2 and cost['fights']==c['total']
 tab('stack-worlds',rows);tab('stack-case',cases);tab('stack-actions',out)
 stats=[]
 for name in ['Tremble','StampedeCard']:
  z=[x for x in rows if x['card']==name];ok=[x for x in z if not x['excluded']]
  for what in ['gain0','gaint','gainu','0minusT','uminusT','0scoreMinusT','uscoreMinusT']:
   v0=np.array([x[what]for x in ok]);bs=rng('stack',what,name).choice(v0,(30000,len(v0))).mean(1)
   l,h=np.quantile(bs,[.025,.975])
   stats.append(dict(card=name,measure=what,assigned=len(z),n=len(ok),mean=v0.mean(),lo=l,hi=h,positive=int(sum(v0>0)),negative=int(sum(v0<0))))
 tab('stack',stats)
 put(X/'audit-stack.json',dict(cost=cost,keys=len(seen),digest=sig(rows),examples=sig(cases)))
 print(cost,[(r['card'],r['measure'],r['n'],r['mean'])for r in stats if r['measure'].endswith('minusT')])
if __name__=='__main__':
 with job():review()
