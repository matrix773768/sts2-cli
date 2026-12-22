"""Held out scoring. Only after all three tracks are closed. 128 rows form ONE decision."""
from syntax import *
def close():
 codecheck('delivery')
 panel={};starts={}
 for label,variant in [('test','strong'),('test','weak'),('deep','strong')]:
  for c in names(label):
   f=file('submission/'+variant,c);v=block(f)
   assert v['identity']==fh('delivery.json') and v['weight']==fh(file('models/'+variant,c))
   assert v['input']==fh(file('public',c))
   panel[c+'@'+variant]=v['hash']
 assert len(panel)==160
 signed('submitted',dict(files=filegroup('delivery.json freeze.json'),at=now(),hashes=panel))
def validate(c,panel,label):
 f=file('submission/'+panel,c)
 assert fh(f)==js('submitted.json')['hashes'][c+'@'+panel]
 z=load(f);p=load(file('public',c));v=load(file('private',c))
 assert fh(file('private',c))==js('issued-'+label+'.json')['hashes'][c][1]
 assert np.array_equal(p['id'],z['id'])and np.array_equal(v['id'],z['id'])
 assert len(set(p['id']))==len(p['id'])
 deep=label=='deep';tree=5 if deep else 4
 rows=[];check=0
 for i,(r,gold)in enumerate(zip(z['rank'],v['gold'])):
  x,y=v['vx'][i],v['vy'][i]
  assert np.array_equal(vector(x,tree,gold),y) and np.array_equal(vector(p['x'][i],tree,gold),p['y'][i])
  for h,m in enumerate(MULTI if deep else MAINS):
   loc=int(r[h]);valid=0;winner=-1
   if loc>0:
    winner=int(z['ids'][i,h,loc-1]);assert 0<=winner and loc<=512
    assert np.array_equal(vector(p['x'][i],tree,winner),p['y'][i])
    valid=int(np.array_equal(vector(x,tree,winner),y))
   if loc<0:check+=1
   rows.append(dict(env=c,panel='B'if deep else panel,case=str(p['id'][i]),layer=int(v['kind'][i]),m=m,first=loc,selected=winner,gold=int(gold),ok=valid,form=int(winner==gold),failure=int(loc<0)))
 return rows,check
def score():
 codecheck('freeze');codecheck('submitted')
 t=time.monotonic();ct=0;n=0;failed=0;entries={}
 for label,panel in [('test','strong'),('test','weak'),('deep','strong')]:
  for c in names(label):
   dest=D/'scores'/panel/(c+'.gz')
   rows,failed0=validate(c,panel,label)
   h=put(dest,rows);ct+=1;n+=len(rows);failed+=failed0
   entries[c+'@'+panel]=h
   if ct%16==0:progress('validation',ct,160,t,'contest.py score')
 assert n==2*64*144*19+32*128*4
 put('scored.json',dict(submission=fh('submitted.json'),rows=n,hashes=entries,invalid=failed,technical=0))
def results(c,panel):
 p=D/'scores'/panel/(c+'.gz')
 assert fh(p)==js(X/'scored.json')['hashes'][c+'@'+panel]
 return unpack(p)
if __name__=='__main__':
 op=sys.argv[1]
 with job('judge-'+op):{'lock':close,'score':score}[op]()
