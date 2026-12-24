from pobase import *
import polab,poentry,oldcheck,deepnative as n,poread,multiprocessing as mp,pocold
def basic(pair):
 n.primed()
 i,j=pair;b=poentry.encounter(oldcheck.donor2(i),j)
 x=poentry.battle(b,dict(PARENT,inspect=True))
 w=x['world'];poread.one(x,PARENT,len(b['prefix']),True)
 a=read(Q/'fixed/base'/f'replay{i}.gz')
 ref=pocold.core(x);ref['world'].pop('depth',None)
 assert pocold.core(a)==ref,pocold.field_diff(pocold.core(a),ref)
 row=[]
 for k,z in enumerate(w['search_log'][:4]):
  t=w['tape'][:z['step']];p=n.path(z,w)
  o=w['depth']['obs'][len(t)];kid=3100178411
  s=n.one_cell(b,t,p,161551,kid,2,32)
  s['shift']=len(b['prefix'])
  put(polab.base/f'{i}-{k}.gz',polab.encode(s),level=1)
  proof,ends=n.check_cell(s,t+p,len(t),kid,o,2)
  row.append([len(t),len(p),len(ends),proof['charge']['physical'],proof['status']])
 return row
def keytest(pair):
 i,j=pair;b=poentry.encounter(oldcheck.donor2(i),j)
 a=read(Q/'fixed/base'/f'replay{i}.gz');w=a['world'];z=w['search_log'][1];t=w['tape'][:z['step']]
 p=n.path(z,w)
 cfg=dict(PARENT,tx_key=161551,tx_at=len(t),tx_force=t+p,tx_offset=len(b['prefix']))
 a=poentry.battle(b,cfg);poread.one(a,cfg,len(b['prefix']),True)
 assert a['world']['tape'][:len(t+p)]==t+p
 put(polab.base/f'{i}-proof.gz',polab.encode(a))
 return a['status'],a['verification']
def run(label,build,case='basic',workers='2'):
 p=Q/'tests'/label;polab.prepare(p,build,case)
 fn=globals()[case]
 with ProcessPoolExecutor(int(workers),initializer=n.startup,initargs=(p,mp.Value('i',0),case=='keytest')) as pool:
  rows=[]
  for v in pool.map(fn,[(0,0),(65,13),(8,0),(1,12),(20,4)]):print(v);rows.append(v)
 put(p/'done.json',rows)

def action(pair):
 import deepplan as plan,deepread
 i,j=pair;b=poentry.encounter(oldcheck.donor2(i),j)
 a=poentry.battle(b,dict(PARENT,inspect=True))
 x,m=plan.offline(a,0,b,2,1,save=True)
 put(polab.base/f'{i}-root.gz',polab.encode(x))
 put(polab.base/f'{i}-raw.gz',polab.encode(m.raw),level=1)
 cfg=dict(PARENT,live='Carry',limit=2,K=2,K0=1,J=32,M=4)
 v=poentry.battle(b,cfg);put(polab.base/f'{i}-live.gz',polab.encode(v),level=1)
 deepread.one(v,cfg,len(b['prefix']),True)
 return [i,len(x['rows']),x['choice']['Sync'],x['choice']['D1'],v['world']['depth']['marks'],v['wall']]

def verifier(pair):
 import deepcert
 i,j=pair;b=poentry.encounter(oldcheck.donor2(i),j)
 p=Q/'tests/act1';x=read(p/f'{i}-root.gz')
 y=deepcert.inspect(b,[],x)
 z=deepcert.audit_live(read(p/f'{i}-live.gz'),b)
 return y,z
