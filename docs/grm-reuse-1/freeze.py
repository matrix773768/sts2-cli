"""Freeze the two panels together. No evaluation is permitted before the fresh delivery receipt."""
from common import *
from syntax import file,names,SEEDS,MAINS
def freeze():
 plan=codecheck('plan');sel=codecheck('selection');codecheck('roster')
 assert protected()==js('baseline.json')['protection']
 for key in ('train','dev'):codecheck('issued-'+key)
 assert all(not file('public',c).exists()for tag in ['test','deep']for c in names(tag))
 assert not (D/'submission').exists()
 assert js('guards.json')['online']==76
 model={k:fh(file('schedulers',k))for k in MAINS if k[0]in ('A','S')}
 assert len(model)==10
 for j in range(5):
  a,b=[load(file('schedulers',i+str(j))) for i in ('A','S')]
  assert np.array_equal(a['counts'],b['counts'])
 inputs={k:fh(X/k)for k in js('baseline.json')['files']}
 signed('freeze',dict(at=now(),roster=fh('roster.json'),choice=fh('selection.json'),files=filegroup('plan.json selection.json roster.json guards.json guards.py develop.py select_dev.py freeze.py solve.py contest.py estimate.py bench.py STUDY.md')|plan['files']|inputs,trees=model,seeds=SEEDS,methods=MAINS,supplement='Independent reimplementation and posthoc diagnosis may not affect decisions or the estimators. Primary decisions from submitted sheets only.'))
 print('A/B frozen',now(),fh('freeze.json'))
def deliver():
 codecheck('freeze')
 weights={};streams=set();ids=set();tasks=set();nonces=set();inputs={}
 for tag in ('pA','pB','train','dev','test','deep'):
  group=codecheck('issued-'+tag);t=time.monotonic()
  for c in names(tag):
   src=file('public',c)
   assert c not in ids and fh(src)==group['hashes'][c][0];ids.add(c)
   z=load(src)
   state=sha(z['lx'].tobytes());assert state not in streams;streams.add(state)
   for val in z['nonce'].tolist():
    assert val not in nonces;nonces.add(val)
   for k in ['lx','mx','x']:
    if k not in z:continue
    for a in z[k]:
     stamp=sha(a.tobytes());assert stamp not in tasks;tasks.add(stamp)
   for i in z['id'].tolist():assert i not in ids;ids.add(i)
   if tag in ('test','deep'):
    for panel in (['strong','weak']if tag=='test'else ['strong']):
     p=file('models/'+panel,c);m=block(p)
     assert m['source']==fh(src) and m['student']==fh('student.py')
     weights[panel+'@'+c]=m['hash']
     inputs[c]=group['hashes'][c]
  progress('bound-'+tag,len(names(tag)),len(names(tag)),t,'freeze.py deliver')
 signed('delivery',dict(at=now(),weights=weights,hashes=inputs,files=filegroup('freeze.json issued-test.json issued-deep.json'),environments=len(streams),unique_problems=len(tasks),id_count=len(ids)))
 print(len(weights),len(streams),len(tasks))
if __name__=='__main__':
 with job('lock-'+sys.argv[1]):{'freeze':freeze,'deliver':deliver}[sys.argv[1]]()
