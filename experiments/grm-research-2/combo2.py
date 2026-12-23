"""Optional development interaction: run only previously unobserved joint interventions."""
from base2 import *
from pilot2 import result,block
from opportunities2 import offers
from readout2 import ci
from choice2 import Policy
import arena3,arena4,safety2
def late(v):
 if not v:return None
 x=v[0];cards=[c.rstrip('+')for c in x['card']]
 if 'Dominate'in cards and cards.index('Dominate')!=x['base']:return (x['t'],cards.index('Dominate'),x['hash'])
 return None
def branch(v):
 import bv,public8
 if v[2].startswith('technical/'):return []
 a=read(U/v[2]);assert a['seed']==v[0]and a['arm']=='L'and fh(U/v[2])==v[3]and a['forced']
 w=a['world'];q={x['step']:x for x in a['query']if x.get('after')};out=[]
 if q:
  for r in w['rows']:
   if r['step']not in q or r['ov']['kind']!='card':continue
   t=r['step'];d=public8.query(w,r,q[t])
   assert sig(d)==q[t]['hash']
   if arena3.qualify_live(d)=='candidate':
    assert arena3.qualify_ref(d)=='candidate'and d['after']and r['ov']['base']==r['action']
    out.append(dict(t=t,base=r['action'],card=[x['projection']['deck'][-1]['kind']for x in r['ov']['candidates'][:3]],hash=q[t]['hash']))
 return out
def prepare():
 assert not (X/'confirm.json').exists()
 ls=offers();a=unbind(lock('alternatives')['data']);r=list(result('alternatives'));assert len(a)==len(r)
 rows=[];ix={(z['s'],z['step'],z['pick']):j for j,z in enumerate(a)}
 tindex={v['s']:v for v in read(U/'singles.gz')if v['base']!=v['target']}
 guard()
 for j,y in enumerate(ls):
  if j%768==0:guard()
  s=y['s'];d0=late(y['late']);v=tindex.get(s);d1=None
  if v:
   t=v['record'];assert a[t]['pick']==v['target']and a[t]['s']==s and a[t]['step']==v['step']
   d1=late(branch(r[t][0]))
  rows.append(dict(s=s,T=None if not v else v['record'],gate=bool(v and v['gate']),D=ix[(s,*d0[:2])]if d0 else None,step=d1))
 p=U/'joint.gz';put(p,rows);q=[x for x in rows if x['step']];assert q
 tag('joint',dict(name='joint',pool='training',arm='R',n=len(q),order=sig([x['s']for x in q]),early='always',late='dom',data=bind(p),at=now(),files=files('choice2.py combo2.py LINK.md alternatives.json')))
 print('additional',len(q),len(rows),sum(x['D']!=None for x in rows))
def play_init():
 arena3.Player=Policy;arena3.boot('joint')
def read_init():
 arena3.Player=Policy;arena3.replay('joint')
def play(j):
 arena3.model.reset();return arena4.launch(j)
def check(v,prior,row):
 arena3.ref.reset();u=arena4.independent(v)
 if u['status']=='NativeFailure':return u
 assert v[0]==prior[0]==row['s']and fh(U/prior[2])==prior[3]
 w=read(U/v[2]);a=read(U/prior[2])
 t,j,h=row['step'];assert u['changed']==[a['forced'][0],t]
 assert w['world']['tape'][:t]==a['world']['tape'][:t]and w['world']['tape'][t]==j!=a['world']['tape'][t]
 assert next(q for q in w['query']if q['step']==t)['hash']==h
 return u
def run():
 name='joint';c=lock(name);a=[x for x in unbind(c['data'])if x['step']];r=list(result('alternatives'))
 assert c['n']==len(a)and c['order']==sig([x['s']for x in a])
 t=time.monotonic();n=48
 with ProcessPoolExecutor(9,initializer=play_init)as pp,ProcessPoolExecutor(2,initializer=read_init)as rp:
  for i in range(0,len(a),n):
   b=block(name,i//n);h=guard();z=a[i:i+n]
   if b.exists():assert read(b)['tasks']==z;continue
   assert left()>7200 and not (X/'confirm.json').exists()
   p={pp.submit(play,['race/joint',v['s'],'R',None]):j for j,v in enumerate(z)}
   v=[None]*len(z);o=v.copy()
   for f in as_completed(p):
    j=p[f];v[j]=f.result();o[j]=rp.submit(check,v[j],r[z[j]['T']][0],z[j])
   rows=[q.result()for q in o]
   put(b,dict(tasks=z,mode=fh(X/'joint.json'),refs=v,reads=rows,h=h))
   update(name,i+len(z),len(a),t,battles=sum(q['battles']for q in rows))
def analyze():
 import audit2
 c=lock('joint');v=unbind(c['data']);seeds=ids('training')[:len(v)]
 a=list(result('alternatives'));l=list(result('opportunities'))
 r={x[0]:(x,y)for x,y in result('joint')};assert len(r)==c['n']
 assert sig(list(r))==c['order']
 rows=[];cnt=Counter()
 for s,q,u in zip(seeds,v,l,strict=True):
  assert s==q['s']==u[0][0]
  x=a[q['T']]if q['T']!=None else u
  y=a[q['D']]if q['D']!=None else u
  z=r[s]if s in r else x if q['T']!=None else y
  if s in r:
   m,d,b,ed=audit2.inspect_path(z[0]);cnt.update(d)
   cnt['reader_ns']+=z[1]['reader_cpu']
   assert m==z[1]['metrics']and z[1]['hash']==z[0][3]and ed==z[1]['changed']
  row=dict(seed=s,gate=q['gate'],Tidx=q['T'],Didx=q['D'],extra=bool(q['step']))
  for k,t in dict(L=u,T=x,D=y,TD=z,gateT=x if q['gate']else u,gateTD=z if q['gate']else y).items():
   assert t[0][0]==s;row[k]=t[1]['metrics']['clear2'];row['hash'+k]=t[0][3]
  rows.append(row)
 tab('worlds-joint',rows);agg=[]
 for k in ('T','gateT','D','TD','gateTD'):
  for prior in (['L',k[:-1],'D']if k.endswith('TD')else ['L']):
   agg.append(dict(rule=k,prior=prior,**ci([r[prior]for r in rows],[r[k]for r in rows],k+'-'+prior)))
 tab('joint',agg)
 put(X/'audit-joint.json',dict(cost=cnt,order=sig(list(r)),rows=sig(rows)))
 print([(z['rule'],z['prior'],z['saved'],z['lost'])for z in agg],cnt)
if __name__=='__main__':
 with job():
  if not (X/'joint.json').exists():prepare()
  safety2.recycle(run);analyze()
