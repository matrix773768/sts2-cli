"""After all predictions have been sealed. Independent roster; local aggregate precedes kit verification."""
from base import *
import selectstats as st
def main():
 close=codecheck('submission');issued=codecheck('issued-main');plan=codecheck('plan');cfg=codecheck('freeze')
 a=js('judged-main.json')['scores'];cases=sorted(names('main'))
 q=plan['per']*4;ns=plan['ns'];index={};data=[]
 for c in cases:
  f=path('scores/main',c);z=load(f)
  assert block(f)['submission']==close['main'][c]and fh(f)==a[c]
  assert z['arms'].tolist()==[f'E{j}'if k=='E'else f"{k}{j}-1024-{cfg['scale']:.2f}" for j in range(ns)for k in ARMS]
  assert len(z['id'])==q
  index[c]={str(i):LAYERS[h]for i,h in zip(z['id'],z['layer'])}
  data.append(z)
 roster=D/'private/roster-main.csv'
 assert fh(roster)==issued['roster']
 with open(roster,encoding='utf8',newline='')as f:
  for r in csv.DictReader(f):assert index[r['env']].pop(r['case'])==r['layer']
 assert not any(index.values())
 z={k:np.stack([s[k]for s in data])for k in ('id','layer','sub','parent')}
 z.update(env=np.array(cases),data=np.stack([s['table'][:,:,[0,2,3,4]]for s in data]).reshape(len(cases),q,ns,4,4).astype('i2'),seed=np.array(SEEDS[:ns]))
 outputs=st.aggregate(z);h={k:table(k,v)for k,v in outputs.items()}
 h['matrix']=save_np('main.npz',**z)
 primary=[v for v in outputs['effects']if v['k']==32 and v['metric']in [x[0]for x in st.CONTRASTS]]
 put('unblind.json',dict(at=now(),scores=fh('judged-main.json'),submission=fh('submission.json'),primary=primary,tables=h))
 for r in primary:print(r['metric'],r['pp'],r['low'],r['high'],r['gain'],r['loss'])
 t=time.monotonic();out={}
 for k,z0 in st.rates(z).items():
  file=io.StringIO(newline='');w=csv.writer(file,lineterminator='\n')
  w.writerow(['env','case','seed','arm','status'])
  for env,ids,p in zip(cases,z['id'],z0.tolist()):
   w.writerows((env,num,s,m,v if v>=0 else 'U')for num,row in zip(ids.tolist(),p)for s,u in zip(SEEDS,row)for m,v in zip(ARMS,u))
  out[k]=put(D/'scores'/f'scores-K{k}.csv',file.getvalue())
  progress('export',K.index(k)+1,len(K),t)
 put('exports.json',dict(roster=issued['roster'],files=out,local=fh('unblind.json')))
def cross():
 cfg=codecheck('plan');export=js('exports.json')
 assert export['roster']==fh(D/'private/roster-main.csv')and export['local']==fh('unblind.json')
 for k in K:
  fromfile=D/'scores'/f'scores-K{k}.csv'
  assert export['files'][str(k)]==fh(fromfile)
  p=X/f'paired-K{k}.json'
  if not p.exists():subprocess.run([sys.executable,'-B','-X','utf8',H/'kit/score.py',D/'private/roster-main.csv',fromfile,'--tier',cfg['tier'],'--out',p],check=True)
  z=js(p)
  assert z['environment_count']==cfg['ne'] and z['bootstrap']==10000 and z['bootstrap_seed']==20261223
  for tag,other in z['comparisons'].items():
   d=next(v for v in readtab('effects')if int(v['k'])==k and v['metric']==tag)
   for a,b in [('gain','gained'),('loss','lost'),('unknown','unresolved_pairs'),('n','pairs')]:
    assert int(d[a])==other[b]
   assert np.allclose([float(d[v])for v in ['lower','upper','low','high','upper_low','upper_high']],
    other['bounds_pp']+other['lower_bound_ci95_pp']+other['upper_bound_ci95_pp'],atol=1.e-9,rtol=0)
   if k==32 and d['passed']!='':assert int(d['passed'])==other['pass']
  print('independent kit',k,fh(p))
if __name__=='__main__':
 with job('aggregate'):
  main();cross()
