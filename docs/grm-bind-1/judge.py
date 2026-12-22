"""Score immutable answer traces in a separate process. No inference."""
from runner import *
def routing(kind):
 z=js(X/('answers-'+kind+'.json'))
 assert z['identity']==fh(X/'freeze.json')
 assert z['receipts'].keys()==set(map(jobkey,workloads(kind=='symbol')))
 return z['receipts']
def files_for(kind,spec,roster):
 key=jobkey(spec);ref=roster[key]
 if kind=='symbol':
  for h,digest in ref['hashes'].items():yield h,output_path(spec,h),digest
 else:yield kind,where(kind,spec),ref['sha']
def loadout(f,h):
 assert js(nppath(f))['hash']==h
 return decode(f)
def scored_file(kind,spec):return D/'judge'/kind/(jobkey(spec)+'.npz')
def bundle(kind,spec,roster,include=False):
 packet=roster[jobkey(spec)]
 score=decode(scored_file(kind,spec))
 if not include:
  for m in (SYM if kind=='symbol' else [kind]):yield m,score[m],None
  return
 outs={h:loadout(f,d)for h,f,d in files_for(kind,spec,roster)}
 if kind=='symbol':
  for m in SYM:
   yield m,score[m],[outs[h]for h in packet['map'][m]]
 else:
  yield kind,score[kind],[{k:v[i]for k,v in outs[kind].items()}for i in range(7)]
def judge(kind):
 code=freeze_id();t=time.perf_counter();notes={};roster=routing(kind)
 todo=list(workloads(kind=='symbol'));seen=0;logical=0
 p=engine()
 for ix,spec in enumerate(todo):
  panel,l,u,b,e=spec;key=jobkey(spec);rows=earned(panel);scored={};times=0;links=roster[key]
  for h,f,digest in files_for(kind,spec,roster):
   z=loadout(f,digest)
   a=correct(p,z,rows)
   scored[h]=a
   seen+=a.size;times+=js(nppath(f))['seconds']
  if kind=='symbol':
   results={m:np.stack([scored[h]for h in links['map'][m]]) for m in SYM}
   assert len(set().union(*(set(v)for v in links['map'].values())))==len(scored)
  else:results=scored
  assert all(v.shape==(7,len(rows))for v in results.values())
  logical+=sum(v.size for v in results.values())
  target=scored_file(kind,spec)
  digest=snapshot(target,results,dict(freeze=code,inputs=sha(raw(links))))
  notes[key]=dict(hash=digest['hash'],seconds=times,logical=sum(v.size for v in results.values()),physical=sum(v.size for v in scored.values()))
  if (ix+1)%30==0 or ix+1==len(todo):progress('score-'+kind,ix+1,len(todo),time.perf_counter()-t,'judge.py '+kind)
 info=js('answers-'+kind+'.json')
 assert info['logical']==logical and info['physical']==seen
 put('scored-'+kind+'.json',dict(freeze=code,physical=seen,logical=logical,sheets=notes))
if __name__=='__main__':
 k=sys.argv[1]
 with job('score-'+k):judge(k)
