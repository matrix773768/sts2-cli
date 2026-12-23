"""Development treatment assignment sees public menu extracts only, clustered world reuse is recorded."""
from base2 import *
from pilot2 import block,result
from opportunities2 import offers
from copy2 import options,match,NEG,POS
from rarity2 import CORE,OPEN
import safety2
def proposals():
 z=offers();q={x['s']:x for x in z};keys={(x['s'],r['t']):r['hash']for x in z for r in x['offers']}
 assert len(z)==len(q)
 ops=match(options(z));rows=[]
 for j,(a,b)in enumerate(ops):
  for d,t in enumerate((a,b)):
   assert int(t['n']>0)==d and t['a']==a['a']and t['menu'][t['target']]==a['menu'][a['target']]and t['menu'][t['other']]==a['menu'][a['other']]
   s=t['s'];m=t['step'];op=t['target']if t['b']==t['other']else t['other']
   rows.append(dict(exp='dose',seq=j,s=s,step=m,pre=keys[s,m],pick=op,info=t))
 assert len(set(x['s']for x in rows))==len(rows)
 for x in z:
  if not x['late']:continue
  v=x['late'][0];s=x['s'];b=v['base'];cs=[k.rstrip('+')for k in v['card']]+['~']
  r=[(2 if k in CORE else 1 if k in OPEN else 0)for k in cs]
  w=r.index(max(r)) if r[b]<max(r) and cs[b] in known() else b
  if w!=b:
   rows.append(dict(exp='wide2',s=s,step=v['t'],pick=w,pre=v['hash'],info=v,group='core'if r[w]==2 else 'open'))
  if 'Dominate'in cs and cs.index('Dominate')not in [w,b]:
   rows.append(dict(exp='more',s=s,step=v['t'],pick=cs.index('Dominate'),pre=v['hash'],info=v))
 from tremble2 import nominate
 nominate(z,rows)
 assert len({(r['exp'],r['s'])for r in rows})==len(rows)
 return rows
@lru_cache(None)
def known():return set(lock('wide')['coefficients'])|{'~'}
def assign():
 r=proposals();p=U/'alternatives.gz';put(p,r)
 tag('alternatives',dict(created=now(),data=bind(p),files=files('copy2.py opportunities2.py branch2.py tremble2.py shadow2.py OPPORTUNITIES.md stable.json'),singles=bind(U/'singles.gz'),frequency=Counter(z['exp']for z in r)))
 print(len(r),Counter(z['exp']for z in r))
def boot():
 import pilot2
 from arena3 import qualify_live
 pilot2.boot(None);pilot2.ww.qualify=qualify_live
def check():
 import pilot2
 from arena3 import qualify_ref
 pilot2.replay(None);pilot2.rw.qualify=qualify_ref
def play(r):
 import pilot2
 j=['race/'+r['exp'],r['s'],'L',[r['step'],r['pick'],r['pre']]]
 return safety2.check(j,pilot2.ww,pilot2.launch,j)
def audit(r,ref,src):
 import pilot2
 from menus2 import cn
 if ref[2].startswith('technical/'):return safety2.absent(ref)
 v=pilot2.independent(ref);t=r['step']
 a=read(U/ref[2]);assert src[0]==a['seed']==r['s']and fh(U/src[2])==src[3]
 l=read(U/src[2]);assert not l['forced']and not l['model']and not a['model']
 assert l['world']['tape'][:t]==a['world']['tape'][:t]
 x,y=(next(q for q in u['world']['rows']if q['step']==t)for u in (a,l))
 assert x['ov_pre']==y['ov_pre']and x['ov']==y['ov']and x['action']==r['pick']!=y['action']
 assert y['ov']['base']==y['action']
 cs=[cn(c['projection']['deck'][-1])for c in x['ov']['candidates'][:3]]
 assert a['forced']==[t,x['action'],r['pre']]
 assert sum(int(z['forced'])for z in a['model_requests']if z.get('forced'))==1
 assert all(z['base']==z['choice']for z in a['model_requests']if z['kind']=='card'and z['step']!=t)
 z=r['info']
 if r['exp']in ('dose','single'):
  assert cs+['~']==z['menu'] and {x['action'],y['action']}=={z['target'],z['other']}
  assert z['n']==sum(d['kind']==z['case']for d in x['ov_pre']['deck'])
 else:
  assert cs==z['card']and z['base']==y['action']
  if r['exp']=='wide2':
   import public8
   from rules2 import cold
   q=public8.query(l['world'],y,next(q for q in l['query']if q['step']==t))
   assert cold(lock('wide'),q)==r['pick']
  else:assert cs[x['action']].rstrip('+')=='Dominate'
 return v
def run():
 k='alternatives'
 if not (X/(k+'.json')).exists():assign()
 a=unbind(lock(k)['data']);t=time.monotonic();refs={v[0]:v for v,z in result('opportunities')}
 with ProcessPoolExecutor(10,initializer=boot)as pp,ProcessPoolExecutor(2,initializer=check)as rp:
  for i in range(0,len(a),64):
   work=a[i:i+64];p=block(k,i//64);h=guard()
   if p.exists():assert read(p)['tasks']==work;continue
   assert left()>10000
   v=[None]*len(work);r=v.copy();s=time.monotonic()
   pending={pp.submit(play,z):j for j,z in enumerate(work)}
   for task in as_completed(pending):
    j=pending[task];v[j]=task.result();r[j]=rp.submit(audit,work[j],v[j],refs[work[j]['s']])
   rows=[f.result()for f in r]
   put(p,dict(tasks=work,refs=v,reads=rows,h=h,seconds=time.monotonic()-s))
   update(k,i+len(work),len(a),t,battles=sum(z['battles']for z in rows))
if __name__=='__main__':
 with job():safety2.recycle(run)
