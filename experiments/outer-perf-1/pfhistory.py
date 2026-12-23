"""Read-only closure audit. No OD1 imports that initialize production. No blind IDs decoded."""
from pfbase import *
from pfhost import affinity
def anchors():
 i=read(Q/'identity.json')
 old=read(U/'closed.json')
 assert fh(U/'closed.json')==fh(D/'closed.json')==i['pins'][(U/'closed.json').relative_to(W).as_posix()]
 records=read(resolve(old['inventory']))
 result={};prev=[];rows=[]
 for k in od.CUTS:
  file=U/f'snapshots/n{k}.gz'
  h=fh(file)
  assert i['pins'][file.relative_to(W).as_posix()]==h
  snap=read(file);assert snap['identity']==old['identity']and snap['roles']==['legacy','training']
  parts=[r['hash']for r in snap['blocks']]
  keys=[[parts[a],b]for a,b in snap['worlds']]
  assert len(keys)==k and keys[:len(prev)]==prev
  rows.append(dict(name='n'+str(k),sha256=h,n=k,prefix=sig(keys)))
  prev=keys
 assert rows[-1]['sha256'].startswith('1917b3e3c005db77')
 return records,old,rows,prev
def engineering_suffix(tag,prev):
 # Digest-only schema test. No index or join is published to a training reader.
 path=run_path(tag)
 state=read(sorted((path/'snapshots').glob('*.gz'))[-1])
 assert state['roles']==['pilot']and state['identity']==fh(path/'start.json')
 books=[load(r,path)['records']for r in state['blocks']]
 suffix=[['PERF-only',state['blocks'][i]['hash'],j]for i,j in state['worlds']]
 assert len(suffix)==read(path/'done.json')['qualified']
 rows=[books[i][j]['seed'] for i,j in state['worlds']]
 assert rows==[d['seed']for b in books for d in b if d['ok']]
 virtual=prev+suffix
 assert virtual[:32768]==prev and virtual[32768:]==suffix
 return dict(test=tag,OD1prefix=sig(virtual[:32768]),hypothetical=sig(suffix),eligible_training=0)
def run():
 # Read-only archive scan. The exclusive PERF writer imports its receipt after completion.
 with contextlib.nullcontext():
  t=clock();h=safe();verify();affinity(m=65280);cpu=time.process_time()
  records,old,rows,prev=anchors()
  assert len(records)==old['files']and len(set(r[0]for r in records))==len(records)
  expect={r[0]for r in records}|{'closed.json','inventory.json.gz'}
  assert {p.relative_to(U).as_posix()for p in U.rglob('*')if p.is_file()}==expect
  def item(r):
   p,n,d=r;f=U/p
   assert '..'not in Path(p).parts and not Path(p).is_absolute() and not f.is_symlink()
   assert f.stat().st_size==n and fh(f)==d,p
   return n
  count=0
  with ThreadPoolExecutor(6)as pool:
   for j in range(0,len(records),2048):
    safe()
    count+=sum(pool.map(item,records[j:j+2048]))
    if j%32768==0:print(now(),j,count,flush=True)
  assert count==old['bytes']
  a=engineering_suffix('windowB',prev)
  z=dict(cpu=time.process_time()-cpu,seconds=clock()-t,start=h,end=safe(),files=len(records),bytes=count,snapshots=rows,order=a,
         inventory=fh(U/'inventory.json.gz'),release=fh(U/'release.json'),complete=True)
  put(X/'tmp/history-scan.json',z);print(now(),len(records),count,round(z['seconds'],2))
def publish():
 with writer():
  verify()
  a=read(X/'tmp/history-scan.json');rows,old,v,_=anchors()
  assert a['inventory']==fh(U/'inventory.json.gz')and a['files']==len(rows)and a['snapshots']==v and a['bytes']==old['bytes']and a['complete']
  put(Q/'history.json',a)
if __name__=='__main__':{'scan':run,'publish':publish}[sys.argv[1]]()
