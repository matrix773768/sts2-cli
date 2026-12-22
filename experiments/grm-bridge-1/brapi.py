"""Public snapshot interface. Action IDs remain outside the encoder."""
from brbase import *
from brmath import Engine,VERSION,TRIALS,validate,nodes
from brfeatures import fingerprint
CHANNELS=('before','successor','delta_from_skip','use','dependence','interaction')
def measure(public_snapshot,option_projection,protocol,measurement_key='online',cache=True):
 """Return all four successors together. Projection order = three visible cards then skip."""
 assert len(option_projection)==4 and len(protocol)<=8192
 view=dict(pre=public_snapshot,states=[dict(public_snapshot,**x)for x in option_projection])
 engine=Engine([view],measurement_key,cache)
 results=[]
 for p in protocol:
  assert p['v']==VERSION and p['id']==sig([VERSION,p['expr']])
  size,depth,draws=validate(p['expr'])
  assert size==p['nodes']and draws*TRIALS==p['draws']
  clock=time.perf_counter_ns();v,n,se=engine.result(p,True);elapsed=time.perf_counter_ns()-clock
  prereqs=[];given={}
  for x in nodes(p['expr']):
   if x[0]in ('tail','ev','mass'):
    prereqs.append(dict(virtual='uniform without replacement',population='all printed instances',sizes=[x[3]-1,x[3],x[3]+1],nativeOpening=False))
   if x[0]in ('sample','given','q75'):
    prereqs.append(dict(virtual='uniform priority, printed cost',capacity=[x[4]-1,x[4],x[4]+1],sample=x[3],trials=TRIALS,claim='feasible greedy only; no native performance bound'))
   if x[0]=='given':given[sig(x)]=engine.den[sig(x)]
  output=[]
  for i,(values,count,err)in enumerate(zip(v[0],n[0],se[0])):
   missing=[CHANNELS[j]for j,u in enumerate(values)if not np.isfinite(u)]
   output.append(dict(value=dict(zip(CHANNELS,values)),paired_n=dict(zip(CHANNELS,count)),se=dict(zip(CHANNELS,err)),missing=missing or None,why='empty or undefined operand, unsupported sample size or no paired conditional support'if missing else None))
  q=any(x[0]=='q75'for x in nodes(p['expr']))
  results.append(dict(id=p['id'],version=VERSION,kind='estimate'if draws else'exact',unit=p['unit'],domain=p['domain'],cost_ns=elapsed,calls=size,trials=TRIALS if draws else 0,conditionalCounts=given,stream_ref=engine.rkey,assumptions=prereqs,
   error_note='quantile term is one 16-draw empirical summary; per-batch SE does not cover quantile uncertainty'if q else'paired draw SE where n>1; exact has zero sampling error',outputs=output))
 return dict(schema=VERSION,pre=fingerprint(public_snapshot),programs=results,physical=engine.stats())
def replacement(view,policy):
 """Plug in a score callable. Inputs are public, skip is the final successor."""
 s=np.asarray(policy(view),float)
 if s.shape!=(4,)or not np.isfinite(s).all():raise ValueError('bad public policy')
 return dict(scores=s.tolist(),choice=int(np.argmax(s)))
def cards(k):
 from brdata import sourcebank
 from brmirror import independent_table
 x=read(U/f'evolution/{k}/network.gz')
 pool={p['id']:p for p in x['bank']}
 sel=read(U/f'library/{"pilot" if k=="pilot" else "fit"}.gz')['network']
 chains=[]
 for child in reversed(x['bank']):
  if child['source']!='rewrite':continue
  parent=pool[child['parent']]
  if parent['source']=='reuse':
   grandparent=pool[parent['parent']];chains=[grandparent,parent,child];break
 assert chains
 samples=[]
 for i,r in itertools.islice(sourcebank(k),4):
  v=r['view'];all0=sel+chains
  value=measure(v['pre'],v['states'],all0,cache=False)
  ref=independent_table(v,all0)
  for j,p in enumerate(value['programs']):
   z=np.array([list(h['value'].values())for h in p['outputs']])
   np.testing.assert_allclose(z,ref[j],rtol=1e-9,atol=1e-9,equal_nan=True)
  samples.append(dict(i=i,measure=value,root=v))
 put(U/f'api/{k}.gz',samples)
 put(X/f'reuse-{k}.json',dict(lineage=chains,independent=[s['i']for s in samples],receipt=bind(U/f'api/{k}.gz')))
 print(k,len(sel),len(samples),len(chains))
if __name__=='__main__':
 with job():cards(sys.argv[1])
