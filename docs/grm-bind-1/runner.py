"""Run a fresh copy of the original VM for each distinct committed program sheet and input."""
from execute import *
from workload import *
def committed(spec):
 path=D/'submit'/(jobkey(spec)+'.gz')
 assert fh(path)==js(X/'submissions.json')[jobkey(spec)]
 book=unpack(path);assert book['freeze']==fh(X/'freeze.json')
 return book
def sheets(spec,rows):
 book=committed(spec)
 assert book['shape']==len(rows)
 requests=list(map(tuple,book['requests']))
 signatures=list(map(B.signature,[q for q,_ in rows]))
 assert requests==sorted(set(signatures))
 lookup={s:i for i,s in enumerate(requests)}
 idx=[lookup[s]for s in signatures]
 streams={};links={}
 for mode in SYM:
  links[mode]=[]
  for seed,items in zip(SEEDS,book['answers'][mode],strict=True):
   code=tuple(tuple(o[0])for o in items)
   assert len(code)==len(requests)
   h=sha(raw(code))
   if h in streams:assert code==streams[h]
   streams[h]=code;links[mode].append(h)
 return {h:[program[j] for j in idx]for h,program in streams.items()},links
def output_path(spec,h):
 return D/'pred/symbol'/jobkey(spec)/(h+'.npz')
def one(path,identity,calculate,repeat):
 if not repeat and rerunlock(path,identity):return js(nppath(path))
 tic=time.perf_counter();v=calculate();dur=time.perf_counter()-tic
 assert np.array_equal((v['ops']>=0).sum(-1),v['cost'][...,4])
 assert np.all(v['cost'][...,0]<=identity['budget'])
 if repeat:
  assert rerunlock(path,identity)
  eq(v,decode(path))
  return js(nppath(path))
 return snapshot(path,v,dict(**identity,seconds=dur,health=safety()))
def replay(kind,repeat=False,count=0):
 code=freeze_id();t=time.perf_counter();symbol=kind=='symbol';done=0
 p=engine(not symbol)
 roster=list(workloads(symbol))
 if repeat:roster.reverse()
 memo={};records={};combined=0
 for i,spec in enumerate(roster):
  name,l,u,k,effect=spec
  rows=calls(name,effect)
  ident=dict(freeze=code,request=jobkey(spec),input=sha(raw(rows)),budget=k)
  if not symbol:
   if (l,u)not in memo:memo[l,u]=loadnet(p,kind,l,u)
   net=memo[l,u]
   identity=dict(**ident,model=fh(network_path(kind,l,u)))
   rec=one(where(kind,spec),identity,lambda:neural(p,net,rows,k),repeat)
   records[jobkey(spec)]={'sha':rec['hash']}
   done+=len(rows)*7
   combined+=len(rows)*7
  else:
   programs,indices=sheets(spec,rows)
   hashes={}
   for h,q in programs.items():
    rec=one(output_path(spec,h),dict(**ident,program=h),lambda:symbolic(p,rows,q,k),repeat)
    hashes[h]=rec['hash']
   records[jobkey(spec)]={'hashes':hashes,'map':indices}
   done+=len(rows)*len(programs);combined+=len(rows)*35
  if (i+1)%10==0 or i==0 or i+1==len(roster):
   progress(kind+('-cold'if repeat else '-eval'),i+1,len(roster),time.perf_counter()-t,'runner.py '+kind+(' cold'if repeat else ''))
  if count and i+1==count:
   print('intentional clean checkpoint',i+1,done)
   return
 f='answers-'+kind+'.json';content=dict(identity=code,physical=done,logical=combined,receipts=records)
 if repeat:
  assert js(f)==content
  put('verified-'+kind+'.json',dict(file=fh(f),packets=len(records),logical=combined,physical=done,elapsed=time.perf_counter()-t))
 else:put(f,content)
 print(kind,repeat,len(records),done,combined)
if __name__=='__main__':
 kind=sys.argv[1];assert kind in NN+('symbol',)
 check='cold'in sys.argv;count=2 if 'checkpoint'in sys.argv else 0
 with job('execute-'+kind+('-cold'if check else '-pilot'if count else '')):replay(kind,check,count)
