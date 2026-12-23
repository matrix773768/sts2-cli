"""Isolated full-L observer, no timing output enters selection, no timing credited to scored arms."""
from pfbase import *
from pfhost import affinity
from pfworker import attach,ROLE,receipt
from pfsem import require,material_core,receipt_core
def inject(*args):
 raise RuntimeError("Never replace a benchmark executable. Use the separate shadow job.")
def child(base,mode):
 global c,prefix8,last,probe
 affinity(m=255)
 os.environ.update(PF_MODE=mode,PF_OUT=str(base/'counters'))
 c,_,_,_=attach(base)
 c.boot()
 import prefix8
 last={};probe={}
 save=c.ww.save;compress=gzip.compress
 def measured_compress(*args,**kw):
  t=clock();data=compress(*args,**kw)
  probe['compress']=probe.get('compress',0)+clock()-t
  return data
 def measured_save(*args,**kw):
  probe.clear();t=clock()
  gzip.compress=measured_compress
  try:return save(*args,**kw)
  finally:
   gzip.compress=compress
   probe['save']=clock()-t
 c.ww.save=measured_save
 f=prefix8.run_full
 def capture(engine,live,s):
  a=f(engine,live,s);last[s]=receipt(a)
  return a
 prefix8.run_full=capture
def work(arg):
 s,mode,path=arg
 t=clock();seen=set((path/'counters').glob('*.json'))
 ref=c.collect((ROLE,s))
 elapsed=clock()-t
 x=last.pop(s);p=path/'receipts'/f'{s}.gz'
 put(p,orjson.dumps(x,option=orjson.OPT_NON_STR_KEYS|orjson.OPT_SERIALIZE_NUMPY),level=1)
 a=read(path/ref[2]);orig=read(U/ref[2])
 require(material_core(a),material_core(orig),[mode,s,'full'])
 import second
 second.full(a)
 assert a['verification']=='FULL'
 counter=Counter()
 files=set((path/'counters').glob('*.json'))-seen
 if mode!='base':
  f,=files;roots,tail=read(f)
  assert [v[0]for v in roots]==[v['step']for v in x['search']]
  counter.update(tail)
  for step,v in roots:counter.update(v)
  assert counter['roots']==len(roots)
  if mode=='observe':assert counter['visited']==x['metrics']['search_steps']
  assert counter['same']+counter['cross']<=counter['calls']
 else:assert not files
 return dict(mode=mode,seed=s,elapsed=elapsed,store=probe.copy(),cpu=a['cpu']/1e9,steps=a['world']['steps'],transitions=x['metrics']['search_steps'],
   native=sum(v['generation_ns']for v in x['search'])*1e-9,rootsN=len(x['search']),fights=len(a['world']['ov_fights']),trace=sig(receipt_core(x)),
   signature=a['signature'],raw=ref,evidence=bind(p,path),probe=[bind(f,path)for f in files],tally=counter)
def run(label,name):
 verify();p=Q/'shadow'/label;binary=resolve(read(p/'meta.json')['binary'],Q)
 assert not (p/name).exists()and label.isalnum()and name.isalnum()
 stages=['base','observe','skip','meter','skip2']
 samples=plans()['trace'];w=p/name
 put(w/'design.json',dict(modes=stages,order=samples,reversed=['observe','skip2'],formal=False,cutoff='same player turn in same fight',native=bind(binary,Q),code=fh(HERE/'pfshadow.py')))
 allrows=[]
 for mode in stages:
  path=w/mode
  build=read(U/'build.json')
  if mode!='base':
   build['binary']=dict(path=binary.relative_to(A).as_posix(),sha256=fh(binary),bytes=binary.stat().st_size)
  put(path/'start.json',dict(at=now(),mode=mode,scope='shadow'))
  put(path/'build.json',build);(path/'counters').mkdir()
  seeds=samples[::-1]if mode in ('observe','skip2')else samples
  with ProcessPoolExecutor(1,initializer=child,initargs=(path,mode.rstrip('2')))as pool:
   data=list(pool.map(work,[(s,mode,path)for s in seeds]))
  rows=sorted(data,key=lambda d:d['seed'])
  if allrows:
   for a,b in zip(allrows[0],rows,strict=True):
    assert a['seed']==b['seed'] and a['signature']==b['signature']and a['trace']==b['trace'],(a['seed'],mode)
  put(path/'done.json',rows);allrows.append(rows)
  print(now(),mode,round(sum(x['elapsed']for x in rows),3),round(sum(x['native']for x in rows),3),flush=True)
 put(w/'results.gz',allrows)
