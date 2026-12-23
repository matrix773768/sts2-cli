"""Blind independent validation. Write machine receipts, with no outcome stream to operators."""
from base2 import *
from pilot2 import block
import audit2
def cache(p):return U/'receipt'/p.parent.name/p.name
def cached(p):
 a=read(cache(p));assert a['input']==fh(p) and a['reader']==fh(HERE/'audit2.py')
 assert a['digest']==sig([a['cost'],a['rows']])
 return a['cost'],a['rows']
def raw(p):
 dest=cache(p)
 if dest.exists():cached(p);return
 d=read(p);cost,rows=audit2.chunk(p);points=[]
 assert len(d['shadow'])==len(d['tasks'])==len(rows)
 for i,(r,t,v)in enumerate(zip(rows,d['tasks'],d['shadow'],strict=True)):
  l,m,control=t;x,y=d['reads'][2*i:2*i+2];s=r[0]
  assert l[1]==m[1]==s and x['arm']=='L'and y['arm']=='R'and not x['alias']
  unavailable='NativeFailure'in r[4:6]
  same=x['path']==y['path'];changed=[q for q in v if q[1]!=q[2]]
  assert same==y['alias'] and same==(not control and not changed and not unavailable)
  if same:assert v==y['cards']and all(q[1]==q[2]for q in v)and all(a==b for a,b in zip(r[2:7:2],r[3:8:2]))
  if not unavailable:
   if control:cost['double_checks']+=int(not changed)
   if not changed:assert not r[1]
   else:
    assert changed==[v[-1]]and changed[0][0]==r[1][0]
    point=next(q for q in d['pairs']if q[0]==s)
    assert [point[1],point[4],point[3]]==changed[0];points.append(point)
 assert d['pairs']==points
 put(dest,dict(input=fh(p),reader=fh(HERE/'audit2.py'),cost=cost,rows=rows,digest=sig([cost,rows])))
def stream(name):
 c=lock(name);t=time.monotonic();n=math.ceil(c['n']/c['batch'])
 for i in range(n):
  p=block(name,i)
  while not p.exists():
   guard();assert left()>710
   runs=[r for r in log('jobs')if r['job']=='trial2-'+name]
   if runs and 'end'in runs[-1]and not p.exists():raise RuntimeError('upstream paused')
   time.sleep(4)
  guard();raw(p)
  if (i+1)%20==0 or i+1==n:update('raw-'+name,i+1,n,t)
def score(name):
 c=lock(name);n=math.ceil(c['n']/c['batch']);m=0
 for i in range(n):
  _,a=cached(block(name,i));m+=len(a)
 assert m==c['n']
 from readout2 import report
 report(name);audit2.review(name,1,cached)
if __name__=='__main__':
 with job():
  (stream if sys.argv[1]=='stream'else score)(sys.argv[2])
