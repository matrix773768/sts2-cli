"""Read-only, separate aggregation. No training/model or stats modules."""
from base4 import *
def recalc():
 m=np.load(OUT/'metrics.npz');auth=np.load(OUT/'verified.npz')['paired']
 assert auth.shape==(104,256,7) and np.array_equal(auth,m['ok'])
 v=m['truth'];w=m['pred']
 assert np.array_equal(w,np.repeat(v[:,:,None],7,axis=2))and np.all(auth)
 a=read('plan.json')
 assert a['parents']==fh('parent.json')and a['proof']==fh('support.json')
 assert a['inputs']=={k:fh(k)for k in a['inputs']}
 assert not read(OUT/'first.gz')
 sections={'main':(0,32),'parallel':(32,36),'chain':(36,40),'synthetic':(40,104),'S':(0,8),'D':(8,16),'F':(16,24),'A':(24,32)}
 def select(s):
  return slice(*(sections[s]if s in sections else (int(s),int(s)+1)))
 rc=loadtab('review');lc=loadtab('labels');pc=loadtab('infer')
 ct=Counter();tp=[];table=[];base=Counter();seeds=a['seeds']
 for k in range(104):
  folder=OUT/'formal'/f'{k:03d}'
  for field,f,rec in [('public','inputs',lc),('truth','truth',lc),('native','raw',lc),('hash','pred',pc),('route_hash','route',pc)]:
   assert fh(folder/(f+'.gz'))==rec[k][field]
  y=read(folder/'truth.gz')
  assert np.array_equal(v[k],np.array([[s['net']for s in t]for t in y]))
  assert int(rc[k]['paired'])==int(auth[k].sum())
  if k<32:assert int(rc[k]['route'])==int(m['route'][k].sum())==1792
  ct['deliveries']+=int(rc[k]['candidates']);ct['windows']+=int(rc[k]['windows'])
  tp.append(7*sum(len(s['resp'])for t in y for s in t))
  if k<32:
   records=read(folder/'inputs.gz')
   signature=tuple(tuple(next(tuple(e['grammar'][1:3])for e in records[i][0][-1]if e['slot']==1))for i in (0,1))
   family=lc[k]['family'];base[family,signature]+=1
   table.append(dict(group=k,family=family,actor=lc[k]['actor'],syntax=str(signature),scores=int(auth[k].sum())))
 for row in loadtab('metrics'):
  i=select(row['label'])
  assert auth[i].size==int(row['paired'])==int(row['correct'])and int(row['TP'])==sum(tp[i])
  assert int(row['FP'])==int(row['FN'])==0 and int(row['queries'])==sum(int(r['candidates'])for r in rc[i])
  assert all(float(row[key])==0 for key in ('damage_mae','block_mae','delta_damage','delta_block','false_root'))
 for r in loadtab('thresholds'):
  t=int(r['gate']);i=select(r['label']);kind=r['kind']
  b=v[i,...,1];p=w[i,...,1].mean(2)
  def threshold(x):
   if kind=='flip':return (x[...,0]<t)&(x[...,1]>=t)
   return x[...,int(kind=='on')]>=t
  assert np.array_equal(threshold(p),threshold(b))
  assert int(r['positives'])==int(threshold(b).sum())and all(float(r[key])==0 for key in ('FP','FN','expected_FP','expected_FN','brier','disagree'))
 for r in loadtab('bounds'):
  assert abs(sum(float(r[k])for k in ('valid','invalid','unexpanded'))-1)<1e-10
  assert 0<=float(r['lower'])<=float(r['upper'])<=1
 for r in loadtab('interventions'):
  assert int(r['n'])==int(r['actor'])==int(r['responses'])==int(r['termination'])==int(r['baseline'])==1792
  assert int(r['request_equal'])==3584
 for r in loadtab('intervals'):
  assert float(r['lo'])==float(r['hi'])==float(r['mean'])==int(r['panel']!='gain')
 for g in 'SDFA':
  h=np.load(OUT/'history'/f'{g}.npz')
  assert np.all(h['pred']==h['y'])
  with np.load(AD/'predictions/Z_E.npz')as f:
   for i,arm in enumerate(['E-G','E-A16']):
    err=f['sides'][i][:,h['ids']]-h['y']
    r=next(u for u in loadtab('old')if u['family']==g and u['arm']==arm)
    assert np.isclose(abs(err).mean(),float(r['mae']))and np.isclose(abs(err[...,1]-err[...,0]).mean(),float(r['delta']))
 result=dict(whole=int(auth.size),main=int(auth[:32].size),paired_roots=int(auth.size//7),main_roots=int(auth[:32].size//7),true_responses=sum(tp),metrics=len(loadtab('metrics')),thresholds=len(loadtab('thresholds')),syntax_groups=len(base),by_family={f:sum(g==f for g,_ in base)for f in 'SDFA'},**ct)
 return result,table
if __name__=='__main__':
 if '--check'in sys.argv:
  out,s=recalc();assert out==read('cross.json');print(out)
 else:
  with job('cross'):
   out,s=recalc();tab('syntax',s);put('cross.json',out);print(out)
