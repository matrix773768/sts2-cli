"""Recount every physical trace with a scalar interpreter and independently reconstruct logical assignments."""
from judge import *
from alignment import allfit,key
from arithmetic import canonical,signature
import scalar
def historical(kind,spec,z):
 panel,l,u,k,effect=spec
 name=None
 if panel=='prior':name='main/b64'
 elif panel=='prior32':name=f'curve/{l}_{u}_primary_64'
 elif panel=='retro'+str(l):name=f'curve/{l}_{u}_{panel}_64'
 elif panel in TRANSFER:name='transfer/'+panel+'64'
 if name:
  v=get_np(parent(f'test/{kind}/{name}.npz'))
  for x in set(v)&set(z):
   a,b=v[x],z[x]
   if x=='ops':
    cut=min(a.shape[2],b.shape[2])
    assert (a[:,:,cut:]==-1).all() and (b[:,:,cut:]==-1).all()
    a,b=a[:,:,:cut],b[:,:,:cut]
   assert np.array_equal(a,b),(kind,name,x)
 return name
def audit(kind):
 sym=kind=='symbol';code=freeze_id()
 roster=routing(kind);specs=list(workloads(sym))
 archives=[allfit(s)for s in SEEDS] if sym else []
 notes={};start=time.perf_counter()
 logs={} if sym else {(r['level'],r['u']):r['check']for r in unpack(parent(f'train/{kind}/log.gz'))}
 for ix,spec in enumerate(specs):
  name,l,u,k,effect=spec
  kk=jobkey(spec);ref=roster[kk];rq=calls(name,effect);n=len(rq);digest=sha(raw(rq))
  truth=earned(name);targets=np.array([scalar.EMPTY if y=='infeasible'else float(Fraction(y))for q,w,y in truth])
  assert all(q==truth[i][0] and w==truth[i^(effect=='twin')][1] for i,(q,w) in enumerate(rq))
  layouts=[(q,scalar.columns(w))for q,w in rq];signatures=[signature(q)for q,w in rq]
  assert signatures==list(map(B.signature,[q for q,w in rq]))
  scored={};hits={};old=None
  if sym:
   book=committed(spec);basis=sorted(set(signatures))
   assert basis==list(map(tuple,book['requests']))
   lookup={s:i for i,s in enumerate(basis)};ixs=[lookup[s]for s in signatures]
   codes={}
   for m in SYM:
    for j,(fit,items)in enumerate(zip(archives,book['answers'][m],strict=True)):
     prefix=fit['index'][key(l,u)]['prefix']
     seen={tuple(a)for a,_,_ in prefix};words={tuple(c)for _,c,_ in prefix}
     seq=[]
     for s,item in zip(basis,items,strict=True):
      a,path,sk,ck,*_=item
      assert sk==(s in seen) and ck==(canonical(a)in words)
      seq.append(a)
     h=sha(raw(seq));assert ref['map'][m][j]==h
     if h in codes:assert codes[h]==seq
     else:codes[h]=seq
  for h,f,d in files_for(kind,spec,roster):
   meta=js(nppath(f))
   assert (meta['input'],meta['freeze'],meta['budget'],meta['request'])==(digest,code,k,kk)
   z=loadout(f,d)
   if sym:
    assert meta['program']==h
    paths=codes[h]
   else:
    assert meta['model']==fh(network_path(kind,l,u))
    old=historical(kind,spec,z)
   shape=(n,) if sym else (7,n)
   assert z['answer'].shape==z['status'].shape==shape
   flat=z['ops'].reshape(np.prod(shape),-1)
   costs=z['cost'].reshape(-1,9)
   assert np.all((flat>=0)==(np.arange(flat.shape[1])[None,:]<costs[:,4:5]))
   assert np.all(flat>=-1)
   mask=np.unpackbits(z['used'].reshape(-1,5),axis=1).astype('i8')@(1<<np.arange(40,dtype='i8'))
   for i,(ops,a,b,c,t) in enumerate(zip(flat.tolist(),z['answer'].flatten().tolist(),z['status'].flatten().tolist(),costs.tolist(),mask.tolist(),strict=True)):
    j=i%n;steps=ops[:c[4]]
    if sym:
     seq=paths[ixs[j]]
     assert steps==seq[:len(steps)] and (b or steps==seq)
    scalar.validate(*layouts[j],k,steps,a,b,c,t)
   hits[h]=np.logical_and(z['status']==0,np.isclose(z['answer'],targets,atol=np.nextafter(1.e-9,0.),rtol=0))
   if not sym and name.startswith('dev')and u:
    sample=logs[l,u]
    a=hits[h]
    assert np.array_equal(a.mean(1),sample['seeds']) and abs(sample['rate']-a.mean())<1e-12
    assert abs(sample['cost']-z['cost'][:,:,0].mean())<1e-12
  if sym:
   assert codes.keys()==hits.keys()
   for m in SYM:scored[m]=np.array([hits[a]for a in ref['map'][m]])
  else:scored=hits
  notes[kk]=dict(traces=sum(a.size for a in hits.values()),logical=sum(a.size for a in scored.values()),old=old,signature_types=len(set(signatures)),proof=sha(b''.join(scored[m].tobytes()for m in sorted(scored))))
  if (ix+1)%10==0 or ix in (0,len(specs)-1):progress('audit-'+kind,ix+1,len(specs),time.perf_counter()-start,'verify_packets.py '+kind)
 put('audit-'+kind+'.json',dict(kind=kind,freeze=code,checks=notes,files=filegroup('scalar.py verify_packets.py arithmetic.py')))
def compare(kind):
 auth=js('scored-'+kind+'.json');v=js('verified-'+kind+'.json');e=js('audit-'+kind+'.json')
 assert e['files']==filegroup('scalar.py verify_packets.py arithmetic.py')
 assert auth['freeze']==e['freeze']==freeze_id()
 assert auth['sheets'].keys()==e['checks'].keys()
 for spec in workloads(kind=='symbol'):
  path=scored_file(kind,spec);k=jobkey(spec);item=e['checks'][k];A=decode(path)
  assert auth['sheets'][k]['hash']==fh(path)
  assert item['proof']==sha(b''.join(A[m].tobytes()for m in sorted(A)))
  assert item['logical']==auth['sheets'][k]['logical'] and item['traces']==auth['sheets'][k]['physical']
 for a,b in [('logical','logical'),('physical','traces')]:
  assert sum(t[b]for t in e['checks'].values())==auth[a]==v[a]
 return dict(physical=v['physical'],logical=v['logical'],old=sum(bool(t['old'])for t in e['checks'].values()),audit=fh('audit-'+kind+'.json'),cold=fh('verified-'+kind+'.json'),score=fh('scored-'+kind+'.json'))
if __name__=='__main__':
 k=sys.argv[1]
 with job('audit-'+k):
  if k=='close':
   codecheck('analysis-lock')
   put('verification.json',dict(at=now(),freeze=freeze_id(),audit={m:compare(m)for m in (*NN,'symbol')},truth=fh('truth-check.json'),analysis=fh('analysis-lock.json')))
  else:audit(k)
