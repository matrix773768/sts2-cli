"""Check labels, membership, key isolation and visible, pair-identical features."""
from workload import *
from arithmetic import truth,label,fields,signature,four
def identity(w):
 return sha(json.dumps(sorted(w),separators=(',',':')).encode())
def verify(emit=True):
 start=time.perf_counter();code=freeze_id();m=engine(False);meta=js(X/'issued.json')
 sources={z['panel']:z for z in readtab('exclusion')}
 seen=set();rec=[];count=0
 def check(name,rows,novel=False):
  nonlocal count
  ids=[identity(w)for q,w,y in rows]
  if novel:assert len(set(ids))==len(ids)and not seen.intersection(ids)
  if name in sources:
   b=sources.pop(name)
   assert int(b['records'])==len(ids) and int(b['unique'])==len(set(ids)) and int(b['added'])==len(set(ids)-seen)
   assert sha(raw(ids))==b['ordered_digest']
  else:assert name=='blind'and sha(raw(ids))==meta['primary']
  seen.update(ids)
  n=0;fieldcount=0
  for i in range(0,len(rows),1024):
   batch=rows[i:i+1024];data=m.Batch([(q,w)for q,w,y in batch])
   for j,(q,w,y)in enumerate(batch):
    yy=label(truth(q,w));assert yy==y,(name,i+j)
    assert signature(q)==B.signature(q)
    for k,slot in enumerate(w):
     assert tuple(data.hidden[j,:,k])==fields(slot)
     fieldcount+=5
    n+=1
   if name in ('blind','primary','diag_new'):
    for vector in (True,False):
     v=data.visible(list(range(7)),vector)
     assert v[:,::2].copy().tobytes()==v[:,1::2].copy().tobytes()
     if not vector:assert not np.any(v[:,:,48:])
  count+=n
  rec.append(dict(panel=name,n=n,goal_count=len({q[0] for q,w,y in rows}),distinct=len(set(ids)),verified_facts=fieldcount,invalid=0))
 def match(key,rows):
  public=calls(key);qs=calls(key,prompts=True)
  assert rows==earned(key) and public==[r[:2]for r in rows] and qs==[r[0]for r in rows]
 for l in range(6):
  for t in ('train','dev','retro'):
   name=t+str(l);rows=dataset(name);check(name,rows,True)
   if t!='train':match(name,rows if t=='dev'else rows[:128])
  if emit:progress('truth',l+1,8,time.perf_counter()-start,'check_data.py')
 for name in ['primary']+TRANSFER:
  rows=dataset(name);check(name,rows);match('prior'if name=='primary'else name,rows)
  if name=='primary':four(rows)
 for k in ['new','grid']:
  rows=unpack(verified(k+'.json.gz',SD,True));check('diag_'+k,rows)
  if k=='new':four(rows)
 e=world();r=random.Random(160337091)
 for k,n in [('probe',128),('lesson',256)]:
  check('kit_'+k,[e.random_question(r,l,i)for l in range(6)for i in range(n)])
 check('local_probe',unpack(D/'prep/pilot.gz'))
 assert len(seen)==meta['excluded']
 for g in (15,16,17):
  name='support'+str(g);rows=unpack(D/'vault'/(name+'.gz'));check(name,rows,True)
  data=unpack(D/'lessonX'/(name+'.gz'));assert [q for q,w,y in rows]==[q for q,c in data]
 if emit:progress('truth',7,8,time.perf_counter()-start,'check_data.py')
 rows=earned('primary');check('blind',rows,True);match('primary',rows)
 assert fh(D/'vault/slots.gz')==meta['slots']
 four(rows,unpack(D/'vault/slots.gz'))
 assert fh(D/'prep/random.key')==codecheck('plan')['key']
 key=(D/'prep/random.key').read_bytes()
 for i in range(2048):
  k=int.from_bytes(hashlib.sha256(key+('primary/%d'%i).encode()).digest(),'big')
  assert not meta['rejected']
  assert e.primary(i,random.Random(k))[0]==rows[4*i:4*i+4]
 for g in (15,16,17):
  name='high'+str(g);rows=earned(name);check(name,rows,True);match(name,rows)
  assert len(rows)==512 and all(q[0]==g and q[1]==6 and q[7]==2 for q,w,y in rows)
  assert all(len(w)==(3 if i%4==0 else 5)+(g==17)*2 for i,(q,w,y) in enumerate(rows))
 assert not sources and len(seen)==meta['eligible']
 proof=dict(freeze=code,n=count,scopes=len(rec),distinct=len(seen),new=2048,paired_visible='DH and DV all 7 seeds, exact bytes',files=filegroup('arithmetic.py check_data.py'))
 if emit:
  progress('truth',8,8,time.perf_counter()-start,'check_data.py')
  proof['rows']=table('truth-check',rec);put('truth-check.json',proof)
 else:
  proof['rows']=fh(X/'tables/truth-check.csv');assert proof==js(X/'truth-check.json')
 print(count,len(seen))
if __name__=='__main__':
 with job('reference-audit'):verify()
