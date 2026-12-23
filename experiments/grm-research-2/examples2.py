"""Retest selected reversals with new keys. Intersection-union p values, then Holm over pairs."""
from base2 import *
from rmetrics2 import reassemble_plan
from rproof2 import root
K='retest'
def val(a,b):
 n=a+b
 return sum(math.comb(n,j)for j in range(0,b+1))/(2**n)
def readback():
 s=lock('retest-admit');a=unbind(lock('retest-check')['data'])
 assert len(s['admit'])==len(a)==60
 seen={tuple(key)for row in read(U/'assay-dev.gz')for key in row['keys']};assert len(seen)==3456
 vals=[];cost=Counter()
 for i,r in enumerate(a):
  guard()
  p=unbind(s['admit'][i]);d,obs,n,used,m=reassemble_plan(K,i)
  assert d['summary']['source']==r and p['file']==bind(root(K,i,'tasks'))and seen.isdisjoint(used)
  assert [pair('dev',4096+128*i+k)for k in range(128)]==r['keys']
  seen.update(used);w=read(root(K,i));v=read(root(K,i,'proof'))
  cost.update(fights=n,b=v['counts'].get('b',0),c=v['counts'].get('c',0),cpu=w['cpu'])
  pub=d['summary']['view']['pre'];di=int(r['direction'])
  x=dict(section=r['section'],seq=r['seq'],slot=i//2,seed=r['seed'],menu_step=r['step'],T=r['menu'][r['t']],A=r['menu'][r['a']],choice=r['menu'][r['pick']],direction=di,
    boss=pub['boss'],act=pub['act'],hp=pub['hp'],n=n//2,blocked=p['exclude']or'',source=r['hash'],proof=v['ref']['hash'])
  if n:
   assert n==256 and len(used)==128 and not x['blocked']
   for u,b in zip(w['rows'],p['receipts'],strict=True):
    assert b[:3]==[u['req'],u['initial'],u['board']]and u['opening']==b[4]
    cost['deaths']+=int(not u['win']);cost['change_at_entry']+=int(u['opening']!=u['hp']);cost['potion_count']+=u['spent']
   pairs=[(1-obs[0,k,'t'][1],1-obs[0,k,'a'][1])for k in range(128)]
   z=Counter(pairs);s0=z[1,0];s1=z[0,1]
   cost['both_dead']+=z[0,0];cost['same_net']+=sum(obs[0,k,'t'][0]==obs[0,k,'a'][0]for k in range(128))
   x.update(t_wins=s0+z[1,1],a_wins=s1+z[1,1],saved=s0,lost=s1,both=z[1,1],neither=z[0,0],delta=(s0-s1)/128,raw_signs=''.join('+'if e>f else '-'if e<f else 'w'if e else 'd' for e,f in pairs),p=val(s0,s1)if di==1 else val(s1,s0))
  vals.append(x)
 assert cost['fights']==s['total']
 tab('case-worlds',vals);out=[];agg=defaultdict(list)
 for x,y in zip(vals[::2],vals[1::2],strict=True):
  assert x['seq']==y['seq'] and x['T']==y['T'] and x['A']==y['A'] and x['direction']==-y['direction']
  p=dict(section=x['section'],slot=x['slot'],seq=x['seq'],s0=x['seed'],s1=y['seed'],T=x['T'],A=x['A'],raw_p=1.,blocked=bool(x['blocked']or y['blocked']))
  if not p['blocked']:
   d=x['direction']*x['delta'];e=y['direction']*y['delta']
   p.update(raw_p=max(x['p'],y['p']),aligned=int(d>0 and e>0),gain=(d+e)/2,side0=d,side1=e)
   agg[x['section']].append(p)
  out.append(p)
 peak=0
 for j,row in enumerate(sorted(out,key=lambda q:q['raw_p'])):
  peak=max(peak,min(1.,row['raw_p']*(30-j)));row['holm']=peak
 tab('case-pairs',out)
 stats=[]
 for k,v in agg.items():
  d=np.array([r['gain']for r in v]);b=rng('retest',k).choice(d,(30000,len(d)),replace=True).mean(1)
  l,h=np.quantile(b,[.025,.975])
  stats.append(dict(section=k,assigned=sum(r['section']==k for r in out),pairs=len(v),aligned=sum(r['aligned']for r in v),holm=sum(r['holm']<.05 for r in v),mean=d.mean(),lo=l,hi=h))
 tab('retest',stats)
 put(X/'audit-retest.json',dict(cost=cost,digest=sig(vals),groups=sig(out)))
 print(cost,stats)
if __name__=='__main__':
 with job():readback()
