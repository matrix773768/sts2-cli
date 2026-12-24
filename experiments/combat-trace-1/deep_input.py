"""Read exactly the sealed DEEP panel and supplier without initializing a policy."""
from pathlib import Path
import sys,csv,orjson,gzip,os
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent/'combat-deep-1'))
import deepstrata as ds,deepreview as rr
from pobase import *
p=204
assert fh(X/'paired.gz')=='9c34575ca6c810dfd0d982610895d66e63079de0c128ff0c33737cb27f48a601'
tag,anc,rec=ds.readroot(p)
obj=rr.armfile(tag,rec['arms']['matrix'])
src,donor,b=ds.globalSupplier(p)
x=obj['x'];w=obj['a']['world'];t=w['search_log'][obj['k']]
assert tag=='root' and p==anc and rec['j']==b['idx']==2 and rec['at']==x['step']==0
assert rec['pub']==x['public'] and rec['entry']==b['hash']
assert src['seed']==donor['seed']==rec['seed']==b['seed'] and w['world']==b['seed']
assert x['character']==ds.core.plan.recipe(t,w['depth']['obs'][0])
assert t['stats']['steps']==192 and t['stats']['stops']['budget']>0
assert w['depth']['obs'][0][0]==w['audit_root_public']['board']
target=L/'combat-trace-1/run01/deep.gz'
a=dict(b=b,q=obj['a'],public=x['public'],ref=rec['arms']['matrix']['artifact']['hash'],entrance=rec['entry'])
with target.open('xb') as f:f.write(gzip.compress(orjson.dumps(a),compresslevel=1,mtime=0))
print(tag,anc,x['character'],b['enc'],t['stats']['stops'],fh(target))
