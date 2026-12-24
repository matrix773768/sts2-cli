"""Explicit semantic comparison boundary. Preserve actions, options, ALL near decisions and quotes."""
from pobase import *
def frac(x,k):return sum(r[k]for r in x)
def slim(r,fields):
 return {k:v for k,v in r.items()if k not in fields}
def semantic(a):
 w=a['world'];r=a['result'];proof=a['proof']
 out=dict(world=slim(w,['por','profile1','inference_ns','restore_us','search_log']),
  proof=slim(proof,['actual_s','outside_s','b_proof_s','c_proof_s']),
  status=a['status'],lanes=a['lanes'],model=a['model_requests'],inputs=a['inputs'],
  core=slim(r,['host','native_profile','wall_s','c_inline_proof_s','b_receipts','c_receipts']),
  search=[slim(t,['generation_ns'])for t in w['search_log']])
 for k in 'bc':
  out[k]=[dict(x,samples=[slim(y,['native_profile'])for y in x['samples']])for x in r[k+'_receipts']]
 return out
def summary(a):
 w=a['world'];p=w['por'];r=a['result'];c=a['proof']['counts'];z=w['search_log'];ee=w['settled']
 np=p['paid'];ts=p['roots']
 assert p['counts']==[sum(k[1]for k in np[1:]),np[0][1]]
 assert [k[0][0]for k in ts]==[t['step']for t in z]
 assert all(k[2][0]==k[2][1]if p['mode']==0 else k[2][1]==(k[5] if p['mode'] in (4,7) else 0) for k in ts)
 assert not p['mode']==2 or p['counts'][0]==0
 assert all(not any(l['co']['calls'])for l in z if 'co'in l and p['mode']==2)
 assert a['verified'] and a['verification']=='FULL' and a['proof']['actual'] and a['proof']['outside']
 assert not r['invalid'] and w['tape']==r['tape'] and w['steps']==len(r['tape'])
 for k in 'bc':assert c.get(k+'_passed',0)==c.get(k+'_submitted',0)
 d=dict(seed=a['seed'],status=a['status'],win=int(a['status']=='Boss2Clear'),act1=int(w['ov_end']['act']==2),hp=w['ov_end']['hp'],
  fights=len(w['ov_fights']),steps=w['steps'],closed=len(ee),potions=sum(x['potions']for x in ee),
  roots=len(z),gen=sum(l['generation_ns']for l in z)*1e-9,cpu=a['cpu']*1e-9,policy=a['policy_ns']*1e-9,
  service=a['service_s'],wall=r['wall_s'],outside=a['od_ns']*1e-9,tape=sig(w['tape']),battle=p['counts'][0],
  enc=sum(x[2]for x in np[1:])*1e-9,fwd=sum(x[3]for x in np[1:])*1e-9,solve=sum(x[4]for x in np[1:])*1e-9,
  branch=sum(x[1]for x in np[3:5]),branchwork=sum(x[0]for x in np[3:5]),branchsec=sum(sum(x[2:4])for x in np[3:5])*1e-9,
  shadow=len(p['public']),stepsOpen=r['search_steps'],fallback=r['actor_fallback'],submittedB=c.get('b_submitted',0),submittedC=c.get('c_submitted',0),
  appliedB=r['b_overrides'],appliedC=r['c_overrides'],bad=sum(x['stats']['invalid']for x in z),
  choices=frac(z,'count'),empty=sum(t['count']==0 for t in z),solo=sum(t['count']==1 for t in z),noPlan=sum(not t[3] for t in ts),ref=frac(z,'has_reference'),
  init=sum(k[1][0]for k in ts)*1e-9,clones=sum(k[1][1]for k in ts)*1e-9,transition=sum(k[1][2]for k in ts)*1e-9,
  ctime=sum(sum(v.values()) for v in r['host']['C_score'].values())*1e-9,calls=sum(a['lanes'].values()),
  msC=sum(len(t['scores']) for t in z if 'scores'in t),longest=max((len(f['actions'])for f in ee),default=0))
 extra=a['proof'].get('extra',{});reviews=p.get('additional',[])
 d.update(anchors=len(p.get('anchors',[])),anchorChange=sum(x['price']!=6 for x in p.get('anchors',[])),anchorCost=sum(k[1][4]for k in ts)*1e-9,anchorSort=sum(k[1][5]for k in ts)*1e-9)
 d.update(cHead=sum(v for k,v in p.get('cHead',{}).items()if k.endswith('/calls')),cRows=sum(v for k,v in p.get('cHead',{}).items()if k.endswith('/batch')),
     coalesce=p.get('pack',{}).get('batches',0),together=p.get('pack',{}).get('items',0))
 d.update(extra=len(reviews),dSubmitted=extra.get('submitted',0),dRejected=extra.get('rejected',0),
     dChange=sum(t['chosen']!=t['actions'][0]for t in reviews),dWidth=sum(t['width']for t in reviews),dPrice=sum(t['price_sec']for t in reviews),
     dProof=extra.get('seconds',0.),dTime=sum(k[1][3]for k in ts)*1e-9)
 return d
def aggregate(rows):
 return {k:round(sum(r[k]for r in rows)/len(rows),6)for k,v in rows[0].items() if isinstance(v,(float,int))and k!='seed'}
def probe():
 tables=[];q=Q/'smoke';fields='win fights roots policy cpu gen enc fwd branchsec solve init clones transition ctime battle branch stepsOpen choices empty fallback submittedB submittedC'.split()
 for mode in '012':
  rows=[]
  for f in sorted((q/'trace').glob('*-'+mode+'.gz')):
   a=read(f);d=summary(a)
   if mode=='0':
    b=read(q/'official'/f"{d['seed']}-x.gz")
    l=semantic(a);r=semantic(b)
    assert l==r,[(k,repr(l[k])[:120],repr(r[k])[:120])for k in l if l[k]!=r[k]]
   rows.append(d)
  u=aggregate(rows)
  print(mode,len(rows),{k:round(u[k],4)for k in fields})
  tables.append(dict(mode=mode,data=rows))
 return tables
if __name__=='__main__':put(X/'probe.json',probe())
