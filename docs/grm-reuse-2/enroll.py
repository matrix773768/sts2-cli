"""One-way commitments. Archive-to-archive input duplicate check without reading any previous answer."""
from common import *
import secrets
TIERS={'S':[24,8,16,24,3,4,4,4],'M':[48,12,32,32,3,8,8,6],'L':[96,24,64,48,5,12,12,8],'L+':[128,32,96,64,7,16,16,12]}
def register():
 assert not Path('roster.json').exists()
 previous=js(P/'roster.json')
 old=unpack(OLD/'private/seed.gz')
 assert set(previous['commit'])==set(old)
 exclude=set(old.values())|set(range(20261222,20261238))|set(range(20261252,20261268))
 data={};ids={};commit={};avoid=set(old)
 for label,count in zip(('pilot','train','dev','main','active','stream'),[4,128,32,96,16,16]):
  ids[label]=[]
  for _ in range(count):
   c=secrets.token_hex(10);s=(1<<160)+secrets.randbits(160)
   assert s not in exclude and c not in avoid
   ids[label].append(c);exclude.add(s);avoid.add(c);data[c]=s;commit[c]=sha(raw(s))
 prefix={k:{g:ids[g][:v[i]] for i,g in [(0,'train'),(1,'dev'),(2,'main'),(5,'active'),(6,'stream')]}for k,v in TIERS.items()}
 signed('roster',dict(at=now(),ids=ids,commit=commit,private=put(D/'private/seed.gz',data),prefix=prefix,tiers=TIERS,seeds=SEEDS,files=filegroup('common.py syntax.py PROTOCOL.md enroll.py baseline.json handoff/GRM-REUSE-2.md handoff/GRM-REUSE-2-SCOPE.md handoff/kit/score.py')))
def old_inputs():
 known=set();ident=set()
 for c in js(P/'roster.json')['commit']:
  z=load(OLD/'public'/(c+'.npz'))
  for k in ('lx','mx','x'):
   if k in z:
    for v in z[k]:known.add(sha(v.tobytes()))
  ident.update(z['id'].tolist())
 assert len(known)==72288
 put(D/'exclusions.gz',dict(blocks=sorted(known),ids=sorted(ident)))
 print('committed',len(js('roster.json')['commit']),len(known),now())
if __name__=='__main__':
 with job('enroll'):
  register();old_inputs()
