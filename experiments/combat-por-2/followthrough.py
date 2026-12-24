"""Read-only descriptive drill-down. Does not run a strategy or select a sample."""
from pobase import *
from reader2 import fetch
from statistics import fmean
def artifact(tag,i,k,j):
 p=Q/'runs'/tag
 row=next(r for r in read(p/'rows'/f'{i}.gz')if r['arm']==k)
 entry=read(resolve(row['artifact'],p))['entries'][j]
 return entry['world'],row['artifact']
def inspect_new():
 data=[]
 for t in read(Q/'panel/sample.gz'):
  if t['kind']!='new':continue
  i,j=map(int,t['id'].split('.'))
  w,ref=artifact('AP',i,'II',j);p=t['detail']['path'];n=len(p)
  turn=w['settled'][0];assert turn['hp']==t['post']['II'] and p in [a for _,a in w['por']['light']['routes'][0][3]]
  data.append(dict(key=t['id'],seed=t['seed'],artifact=ref,opportunity=t['detail'],name=turn['enc'],first=w['tape'][0]==p[0],
      path=w['tape'][:n]==p,tape=w['tape'][:n],actions=[v[2]for v in turn['actions'][:n]],hand=t['hand'],hp=t['post']))
 return data
def boss():
 rows=[]
 for i,seed,items in fetch('AF','AF'):
  by={r['arm']:r['items']for r in items}
  for j,(a,b)in enumerate(zip(by['I'],by['II'])):
   if a['boss']!=2 or not a['win']or b['win']:continue
   assert a['entry']==b['entry']and a['name']==b['name']
   rows.append(dict(i=i,seed=seed,entry=j,monster=a['name'],outcomes={k:x[j]['hp']for k,x in by.items()}))
 assert len(rows)==6
 s=rows[0];traces={}
 for k in ['I','II']:
  w,r=artifact('AF',s['i'],k,s['entry']);e=w['settled'][0]
  assert e['hp']==s['outcomes'][k]
  t=[u[2]for u in e['actions']]
  traces[k]=dict(artifact=r,actions=t,route=w['por']['light']['route'],turns=len(e['cs']),potions=e['potions'],start=w['audit_root_public']['board']['hp'])
 n=0
 for a,b in zip(traces['I']['actions'],traces['II']['actions']):
  if a!=b:break
  n+=1
 return dict(losses=rows,first=traces,prefix=n)
def pilot():
 result=[]
 for k in ('II3','II','II12'):
  items=[next(x for x in r if x['arm']==k)['items']for _,_,r in fetch('pilot','K0')]
  assert len(items)==32
  a=sum(items,[])
  result.append(dict(arm=k,n=len(a),hp=fmean(fmean(v['hp']for v in g)for g in items),cpu=fmean(y['cpu']for y in a),wins=sum(v['win']for v in a)))
 return result
def run():
 z=dict(new=inspect_new(),boss=boss(),K0=pilot())
 if ARC:assert z==read(X/'followthrough.json')
 else:put(X/'followthrough.json',z)
 print('matched prefix',sum(t['first']for t in z['new']),sum(t['path']for t in z['new']),len(z['new']),z['K0'])
if __name__=='__main__':run()
