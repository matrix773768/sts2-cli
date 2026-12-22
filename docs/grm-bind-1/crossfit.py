"""Verify incremental counts and archived models independently against original unit-weight fitter."""
from learn import *
def confirm(emit=True):
 start=time.perf_counter();plan=codecheck('plan')
 docs=[lesson(l)for l in range(6)]
 p=engine();t=teacher(p)
 checks=[];stored={};valid=0;rawfits=0
 ledger={(t['arm'],int(t['seed']),key(t['topic'],t['dose'])):t for t in readtab('training')}
 for l,rows in enumerate(docs):
  assert len(rows)==TRAIN[l]
  originals=dataset('train'+str(l))
  assert all(q==a and code==t.program(a,j%2) for j,((q,code),(a,w,y))in enumerate(zip(rows,originals,strict=True)))
 for j,seed in enumerate(SEEDS):
  saved=readfit(seed);pool=[];processed=set()
  def compare(name,items,direct):
   nonlocal rawfits,valid
   assert name not in processed
   processed.add(name)
   x=saved['index'][name];observed=Counter((B.signature(q),B.canon(c))for q,c in items)
   assert raw(x['prefix'])==raw([[s,c,count]for (s,c),count in observed.items()])
   assert len(observed)==len(set(s for s,c in observed))
   for arm in SYM:
    rec=ledger.pop((arm,seed,name));m=loadmodel(saved,name,arm)
    h=sha(raw(state(m,arm)))
    assert rec['model']==h and int(rec['roots'])==len(items)
    if (arm,h) not in stored:stored[arm,h]=fingerprint(m)
    assert stored[arm,h]==rec['function']
    assert int(rec['labels'])==sum(len(c)*v for (s,c),v in observed.items())
    other=build(observed,arm)
    assert raw(state(other,arm))==raw(state(m,arm))
    if direct and items:
     ref=B.fit(items,arm)
     assert raw(state(ref,arm))==raw(state(m,arm)),(seed,name,arm)
     rawfits+=1
    valid+=1
   if direct:checks.append(dict(seed=seed,topic=name,n=len(items),modes=len(SYM)))
  for l,rows in enumerate(docs):
   ids=np.random.Generator(np.random.PCG64(np.random.SeedSequence([seed,l]))).permutation(len(rows))
   assert sha(ids.astype('<i4').tobytes())==plan['streams'][6*j+l]['digest']
   cur=[rows[k]for k in ids];first={}
   known=set(q[0]for q,c in pool)
   for pos,(q,c)in enumerate(cur,1):
    if q[0]not in known:first.setdefault(q[0],pos)
   for n in sorted(set(DOSES+(len(cur),)+tuple(first.values()))):
    compare(key(l,n),pool+cur[:n],(j==0 and n==len(cur))or (n==96 and l==j%3))
   pool.extend(cur)
  for g in (15,16,17):
   for n in (1,4):compare(key(g,n),pool+supports(g)[:n],j==0 and n==4)
  assert len(processed)==len(saved['index'])
  if emit:progress('rebuild',j+1,7,time.perf_counter()-start,'crossfit.py')
 assert not ledger
 proof=dict(models=valid,reference_fits=rawfits,original_examples=sum(TRAIN),states=len(stored),checks=checks)
 if emit:put('fit-proof.json',proof)
 else:assert proof==js(X/'fit-proof.json')
 print('verified',valid,rawfits,len(stored))
if __name__=='__main__':
 with job('learning-check'):confirm()
