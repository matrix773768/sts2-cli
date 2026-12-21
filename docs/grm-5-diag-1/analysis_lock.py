from core import *
if __name__=='__main__':
 with job('analysis-lock'):
  check()
  files={p.name:fh(p)for p in X.glob('*.py')}
  for k in files:compile(Path(k).read_bytes(),k,'exec')
  assert all(f in files for f in ['effects.py','paths.py','validate.py','analysis.py'])
  from analysis import *
  a=np.array([True,True,False,False]);b=np.array([False,True,True,False])
  assert transition(a,b)['lost']==transition(a,b)['kept']==transition(a,b)['gained']==1
  assert np.array_equal(interval(np.zeros((7,2048))),[0.,0.])
  assert combine('*','D','A')=='AD'and combine('*','RD','B')=='BDR'
  assert js(D/'ops.json')[0:5]==['amount','act','respond','cost','level']
  x=put('analysis-lock.json',dict(at=now(),files=files,protocol=fh('plan.json'),reason='Before any inspection of new outcomes. Classify by a witnessed last dependency only. Keep numeric equivalence separately. Additional code for reporting, sample extraction, readback and packaging only.'))
  print(now(),x)
