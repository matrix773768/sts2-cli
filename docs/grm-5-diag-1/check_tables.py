"""Standard-library readback of submitted tables. Does not touch weights or import runtime modules."""
import csv,math,json,sys,hashlib
from collections import Counter
from pathlib import Path
X=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def js(p):return json.loads((X/p).read_bytes())
def tab(k):
 with (X/f'tables/{k}.csv').open(encoding='utf-8-sig')as f:return list(csv.DictReader(f))
def idx(k,fields):
 rows=tab(k);d={tuple(r[i]for i in fields.split()):r for r in rows}
 assert len(d)==len(rows),k
 return d
def check():
 assert __debug__
 for lock in [js('plan.json')['code'],js('analysis-lock.json')['files']]:
  for k,h in lock.items():assert sha(X/k)==h,k
 assert sha(X/'plan.json')==js('analysis-lock.json')['protocol']==(X/'plan.sha256').read_text().split()[0]
 p=js('plan.json');st=p['stages'];a0=p['arms']
 assert len(tab('prior'))==24 and sum(int(x['rows'])for x in tab('labels'))==32128
 for r in tab('prior'):
  if r['stage']==st[0]:assert r['L3start']==r['param']
 t=idx('transitions','arm panel stage subset');kit=idx('kit-paired','arm panel stage subset')
 assert len(t)==len(kit)==96
 seed=tab('by-seed');strata=tab('strata');cold=0;allrows=0
 for a in a0:
  ck=tab('cold-'+a);payments=tab('payment-'+a)
  assert len(payments)==len(ck)==34
  for r in ck:
   n=8192 if a=='DV'and r['stage']in st[:2]and r['panel']=='new'else dict(old=128,new=128,grid=960,rev=960,pre=960,submit=960,dev=32)[r['panel']]
   assert int(r['rows'])==n and int(r['exact'])==n*7
   cold+=n*7
  allrows+=sum(int(x['total'])for x in payments)
  assert all(int(x['paid'])<=int(x['total'])*64 for x in payments)
  independent=idx('independent-'+a,'arm panel stage subset')
  assert len(independent)==24
  for k,row in independent.items():
   truth=t[k];r=kit[k]
   equal='base current kept lost gained both_wrong lost_legal'.split()
   for j in equal:assert int(row[j])==int(truth[j]),(j,k)
   for f,g in zip(('n','ref','ok','lost','gained','lost_legal'),('n','base','current','lost','gained','lost_legal')):assert int(truth[g])==int(r[f])
   for u in ('delta','low','high'):
    if r[u]!='':assert math.isclose(float(truth[u]),float(r[u]),abs_tol=1e-12)
   assert truth['rate_lower']==truth['rate_upper'] and int(truth['unresolved'])==0
   for z,count in [(seed,7),(strata,8)]:
    sub=[v for v in z if (v['arm'],v['panel'],v['stage'],v['subset'])==k]
    assert len(sub)==count
    for j in equal[:-1]:assert sum(int(u[j])for u in sub)==int(truth[j])
  milestones=idx('milestones-'+a,'stage scope cell');errors=tab('errors-'+a)
  for (s,part,c),m in milestones.items():
   assert int(m['after_reduce'])<=int(m['correct']) and int(m['reduction'])<=int(m['column'])<=int(m['all_fields'])
   assert sum(int(m[k])for k in 'reference direct invalid loop over no_stop'.split())==int(m['n'])
   assert sum(int(z['total'])for z in errors if (z['stage'],z['scope'],z['cell'])==(s,part,c))==int(m['n'])
   if part=='all'and c=='-1':
    assert int(m['correct'])==int(t[a,'new',s,'all']['single'])
    assert int(m['n'])==57344
  for r in tab('histories'):
   if r['arm']==a:assert len(r['pattern'])==6
 kit=idx('kit-crossed','arm stage mode goal reduction threshold')
 assert len(kit)==2880
 grids=idx('grid','arm stage mode goal t')
 pre=idx('prefix','arm stage mode goal reduction t')
 for key,v in kit.items():
  a,s,m,g,r,th=key;j='0'if th=='regular'else '1';d=grids[a,s,m,g,j]
  if r=='both':assert int(d['both'])==int(v['ok'])
  else:
   e=pre[a,s,m,g,r,j]
   assert (e['correct'],e['rescued'],e['spoiled'])==(v['ok'],v['gained'],v['lost'])
 for k,v in grids.items():
  a,s,m,g,threshold=k
  if m=='rev'and g=='7':assert v['both']==grids[a,s,'pre',g,threshold]['both']
  assert int(v['triple'])<=int(v['both'])<=int(v['n'])
 for r in tab('grid-ci'):
  if r['goal']=='7'and r['mode']=='rev':continue
  assert float(r['low'])<=float(r['high'])and int(r['n'])==512
 assert sum(int(r['count'])for r in tab('instruction-context'))==86016
 assert sum(int(v['L2min'])for v in tab('supervision')if v['level']=='3')==25
 assert len(t)==96 and len(kit)==2880 and allrows==11375616 and cold==695296
 print('All cross-checks pass',len(t),'transitions',len(kit),'factorial cells',allrows,'scored',cold,'cold')
 return dict(transitions=len(t),crossed=len(kit),scored=allrows,cold=cold)
if __name__=='__main__':check()
