"""Decode scored answers after every arm and both auxiliary panels are sealed."""
from common import *
assert fh(X/'stats.py')=='8da81a92a482a5283bb5669aaad7ed385dca0af5373e1d2a5aa140c8086c62cb'
import stats
def main():
 submission=codecheck('submission');gate=codecheck('delivered')
 groups=sorted(names('main'));scored=[];checks={};t=time.monotonic()
 for i,c in enumerate(groups):
  f=path('scores/main',c);m=block(f);checks[c]=m['hash']
  assert m['input']==submission['main'][c]and m['private']==gate['private'][c]
  a=load(f);scored.append(a)
  assert np.array_equal(scored[0]['arms'],a['arms'])
  assert not a['table'][:,:,4].any()
 roster=D/'private/roster.csv';assert fh(roster)==gate['roster']
 ids={str(v):dict(zip(a['id'].astype(str),a['layer']))for a,v in zip(scored,groups)}
 with open(roster,encoding='utf8')as f:
  items=list(csv.DictReader(f));assert len(items)==24576
  for row in items:assert row['layer']==LAYERS[ids[row['env']].pop(row['case'])]
 assert not any(ids.values())
 z={k:np.stack([a[k]for a in scored])for k in ('id','layer','sub','parent')}
 z.update(env=np.array(groups),arms=scored[0]['arms'],data=np.stack([a['table'][:,:,[0,2,3,4]]for a in scored]).astype('i2'))
 assert np.all(z['data'][...,3]==0)
 result=stats.aggregate(z)
 h={k:table(k,b)for k,b in result.items()};h['matrix']=save_np(X/'main.npz',**z)
 primary=[q for q in result['effects']if q['k']==32 and q['metric']in [m[0]for m in stats.TESTS]]
 gates=all(int(q['passed'])for q in primary[:3])
 put('unblind.json',dict(at=now(),scored=checks,summary=primary,eligible=gates,tables=h,submission=fh('submission.json')))
 for v in primary:print(v['metric'],v['pp'],v['low'],v['high'],v['gain'],v['loss'])
 expanded=stats.select(z);reports={}
 for k in K:
  data=stats.hits(expanded,k).astype('i1')
  out=io.StringIO(newline='');w=csv.writer(out,lineterminator='\n')
  w.writerow('env case seed arm status'.split())
  for c,questions,answers in zip(groups,z['id'],data):
   for num,a in zip(questions.tolist(),answers.tolist()):
    w.writerows((c,num,s,m,v)for s,per in zip(SEEDS,a)for m,v in zip(ARMS,per))
  fn=D/'scores'/('scores-K'+str(k)+'.csv')
  token=put(fn,out.getvalue())
  reports[k]=token;progress('export',K.index(k)+1,3,t,'analysis2.py')
 put('exports.json',dict(roster=gate['roster'],files=reports,primary=fh('unblind.json')))
def cross(k):
 assert int(k)in K;v=js('exports.json')
 roster=D/'private/roster.csv';out=D/'scores'/('scores-K'+k+'.csv')
 assert fh(roster)==v['roster']and v['files'][k]==fh(out)
 dst=X/('paired-K'+k+'.json')
 if not dst.exists():
  subprocess.run([sys.executable,'-B','-X','utf8',H/'kit/score.py',roster,out,'--tier','L+','--out',dst],check=True)
 result=js(dst)
 for key,a in result['comparisons'].items():
  r=next(q for q in readtab('effects')if q['k']==k and q['metric']==key)
  assert int(r['gain'])==a['gained']and int(r['loss'])==a['lost'] and int(r['n'])==a['pairs']
  assert a['unresolved_pairs']==0 and a['lower_bound_ci95_pp']==a['upper_bound_ci95_pp']
  assert np.allclose([float(r[h])for h in ['pp','low','high']],[a['estimate_pp'],*a['lower_bound_ci95_pp']],atol=1.e-9,rtol=0)
  if 'pass'in a:assert int(r['passed'])==a['pass']
 print('kit PASS',k,fh(dst))
if __name__=='__main__':
 with job('analyze'+'-'.join(sys.argv[1:])):
  if len(sys.argv)>1:cross(sys.argv[1])
  else:main()
