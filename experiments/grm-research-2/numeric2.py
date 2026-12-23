"""Second, CPU-only reconstruction of held-out GLM scores. No solver or deployment routines."""
from base2 import *
def stream(k):
 for p in sorted((U/k).glob('*.gz')):
  yield from read(p)
def predict(v,name,weights):
 # The readout was fitted with single-precision covariates.
 c=Counter(k.rstrip('+')for k in v['deck'])
 u=Counter(k.rstrip('+')for k in v['deck']if k.endswith('+'))
 m=Counter(v['relic']);q=Counter(v['pot']);cast=lambda x:float(np.float32(x))
 b=v['boss'];w=lambda key:weights.get(key,0.)
 p=[10*w('const'),w('pop:L'),5*w('boss:'+b),cast((v['h']-70)/7)*w('hp'),cast((v['m']-80)/10)*w('mx'),cast((v['g']-150)/120)*w('gold'),cast(sum(len(g)>0 for g in v['enc'])/1.5)*w('ench')]
 for cards,pfx in [(m,'R:'),(q,'P:'),(c,'C:')]:p.extend(n*w(pfx+k)for k,n in cards.items())
 for k,n in c.items():
  p.extend([cast(.53*u[k])*w('U:'+k),cast(.56*(n-1))*w('D:'+k),cast(.55*n)*w('T:'+b+':'+k)])
 lp=math.fsum(p)
 return lp
def verify():
 guard();e=list(stream('compare'));t=list(stream('entrances'))
 s=[r['s']for r in e+t];assert len(s)==len(set(s))==3584+23552
 assert all(v['group']=='L'for v in e)
 a=[(r['s'],v)for r in e for v in r['entries']if v['a']==2]
 recent=[r['s']for r in t for v in r['entries']if v['a']==2]
 old0=[r['s']for r in stream('p0')for v in r['entries']if v['a']==2]
 pool=recent+old0
 assert len(set(pool)|set(r['s']for r in e))==len(pool)+len(e)
 summary=[];m=read(X/'boss-model.json')['groups']['mix1']
 policies=[lock('card'),lock('stable')];assert policies[0]['coefficients']==policies[1]['coefficients']
 for cohort in ['local','old','pool']:
  guard();r=read(U/f'glm/{cohort}.gz');meta=r['meta'];lst=dict(local=recent,old=old0,pool=pool)[cohort]
  assert meta['train']==len(lst)and meta['order']==sig(lst)and meta['dev']==[s for s,v in a]
  assert r['y']==[v['y']for s,v in a]
  orig={u['model']:u for u in readtab('glm-'+cohort)}
  for k in ('main','copy','target'):
   if k not in r['models']:continue
   w=dict(zip(meta['names'],r['models'][k]['weights'],strict=True))
   assert all(x==0 for term,x in w.items()if term.startswith('@'))
   vals=np.asarray([predict(v,g,w)for g,v in a])
   y=np.array(r['y']);p=1/(1+np.exp(-vals))
   loss=np.logaddexp(0,vals)-y*vals
   e1=float(np.max(abs(p-r['readout'][k][0])));e2=float(np.max(abs(loss-r['readout'][k][1])))
   assert e1<1.e-10 and e2<1.e-9,(e1,e2)
   assert abs(loss.mean()-float(orig[k]['nll']))<1.e-10
   assert abs(((p-y)**2).mean()-float(orig[k]['brier']))<1.e-10
   summary.append(dict(cohort=cohort,model=k,n=len(a),score_error=e1,loss_error=e2))
   if k=='target'and cohort=='pool':
    z=policies[0]['coefficients']
    for card,d in z.items():
     for label,q in [('mix1',m['weights']),('total',w)]:
      assert d[label]['main']==q.get('C:'+card,0.)
      assert d[label]['up']==q.get('U:'+card,0.)*.53
      assert d[label]['dup']==q.get('D:'+card,0.)*.56
    print('projection',len(z))
 tab('audit-predictors',summary);print('max',max(x['loss_error']for x in summary))
if __name__=='__main__':
 with job():verify()
