"""Stage gate. This script was run before writing the direct generator."""
from pobase import *
import series
def gate():
 verify()
 with writer():
  assert not (Q/'i-lock.json').exists()
  assert not (X/'routes.rs').exists()
  cfg=series.arm('I')
  j=dict(at=now(),identity=fh(Q/'identity.json'),role='dev',cfg=cfg,
     build=bind(Q/'build/i1/meta.json',Q),archive={},runs={})
  for k in ('pobase.py','polab.py','prior.py','fixed.py','labtest.py','ifreeze.py','pobuild.py','pojob.py','series.py','light.rs','patch2.py','calibrate.py'):
   j['archive'][k]=put(Q/'stage1'/k,(HERE/k).read_bytes())
  for k in ['light.rs','patch2.py']:assert fh(Q/'build/i1/overlay'/k)==j['archive'][k]
  for tag in ['W0','D0','S0','IF0','IN0','SF0']:
   path=Q/'runs'/tag
   m=read(path/'done.json')
   assert m['n']==m['ok']==32 and m['errors']==0
   rs=[series.get(tag,i)[0]for i in range(32)]
   for z in rs:
    assert z['ok']and z['check']['combat']==0 or tag=='D0' and z['arm']=='Official'
    assert z['seed']==series.ancestor('dev',z['i'])
    if tag in ['IF0','IN0']:assert read(Q/'plans'/f'{tag}.json')['arms']==dict(I=cfg)
    resolve(z['artifact'],path)
   values=[sum(v['hp']for v in z['items'])/len(z['items']) for z in rs]
   changes=sum(sum(v['light'][9]for v in z['items'])for z in rs)if tag.startswith('I')else 0
   cost=sum(v['cpu']for z in rs for v in z['items'])
   m.update(plan=fh(Q/'plans'/f'{tag}.json'),rows=sig(rs),changed=changes,cpu=cost,meanHP=sum(values)/len(values),wins=sum(v['win'] for z in rs for v in z['items']))
   print(tag,m['wins'],m['fights'],round(m['meanHP'],4),round(cost,2),changes)
   j['runs'][tag]=m
  for k in ['fixed/a/fixed.json','prior/a/cold/done.json','prior/b/fault/done.json','test/it0/done.json','test/it0/small.json']:
   j[k]=bind(Q/k,Q)
  j['end']=now()
  h=put(Q/'i-lock.json',j);assert h==put(X/'i-lock.json',j)
  event('I-H fixed',digest=h)
  print(j['end'],h)
if __name__=='__main__':gate()
