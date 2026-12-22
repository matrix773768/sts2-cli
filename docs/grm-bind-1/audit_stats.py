"""Alternative count path from per-row scores attested against independent scalar replay."""
from judge import *
import check,arithmetic
def matrices():
 waves={}
 for kind in NN+('symbol',):
  sym=kind=='symbol'
  for spec in workloads(sym):
   name,l,u,k,intervene=spec
   if name not in ('primary','prior','prior32'):continue
   stage=1 if l==3 and u==256 else {2:0,3:2,4:3,5:4}[l]
   data=decode(scored_file(kind,spec))
   for m,hit in data.items():
    assert hit.dtype==bool
    waves[m,name,stage,k if intervene=='clean'else 'twin']=hit
 return waves
def reduce4(matrix):
 return matrix[:,0::4]&matrix[:,1::4]&matrix[:,2::4]&matrix[:,3::4]
def as_dict(a):
 return {(j,SEEDS[t]):q[i:i+4] for t,q in enumerate(a.tolist())for j,i in enumerate(range(0,len(q),4))}
def delta(a,b,reference,groups,weights):
 cells=check.paired(as_dict(a),as_dict(b))
 x,y=reduce4(a),reduce4(b);diff=y.astype(int)-x
 for k,v in [('n','n'),('keep','both_right'),('lost','loss'),('gained','gain'),('neither','both_wrong'),('delta','delta_lower'),('delta','delta_upper')]:
  assert reference[k]==cells[v]
 assert not cells['technical'] and reference['seeds']==[sum(z)/2048 for z in diff.tolist()]
 assert [reference['pre'],reference['post']]==[x.sum(),y.sum()]
 assert reference['omit']=={str(u):float(diff[:,[i for i,q in enumerate(groups)if q!=u]].mean())for u in set(groups)}
 samples=np.sort(weights@diff.sum(0))
 def percentile(num):
  pos=(len(samples)-1)*num/1000
  i=int(pos)
  return (samples[i]*(1-(pos-i))+samples[i+1]*(pos-i))/x.size
 assert abs(reference['lo']-percentile(25))<1e-13 and abs(reference['hi']-percentile(975))<1e-13
 return dict(cells=cells,low=percentile(25),high=percentile(975),draws=sha(samples.tobytes()))
def check_tables(w):
 for i,r in enumerate(readtab('curves')):
  m=r['arm'];j=i%5
  a=reduce4(w[m,'primary',j,64])
  assert int(r['hit'])==a.sum()and int(r['n'])==a.size and float(r['rate'])==a.mean()
  assert int(r['prior32'])==reduce4(w[m,'prior32',j,64]).sum()
 for r in readtab('paired-seeds'):
  assert int(r['hit'])==reduce4(w[r['arm'],'primary',int(r['stage']),64])[SEEDS.index(int(r['seed']))].sum()
 for r in readtab('layers'):
  assert int(r['hit'])==reduce4(w[r['arm'],'primary',int(r['stage']),64])[:,int(r['stratum'])::8].sum()
 for r in readtab('budgets'):
  k=r['budget'];a=reduce4(w[r['arm'],'primary',4,int(k) if k.isdigit()else k])
  assert a.sum()==int(r['hit'])
 counts={}
 for m in NN+SYM:
  hist=zip(*(reduce4(w[m,'primary',i,64]).astype(int).flatten().tolist()for i in range(5)))
  counts[m]=Counter(''.join(map(str,row))for row in hist)
 for r in readtab('patterns'):assert counts[r['arm']][r['pattern']]==int(r['n'])
 for r in readtab('retention'):
  start,end=map(int,(r['start'],r['end']))
  seq=counts[r['arm']] if r['seed']=='all'else Counter(''.join(map(str,row))for row in zip(*(reduce4(w[r['arm'],'primary',i,64])[SEEDS.index(int(r['seed']))].astype(int).tolist()for i in range(5))))
  h=Counter()
  for code,num in seq.items():h[code[start]+code[end]]+=num
  assert [h[b] for b in ('11','10','01','00')]==[int(r[k])for k in ('keep','lost','gained','neither')]
  assert (str(h['11']/(h['11']+h['10'])) if h['11']+h['10'] else 'NA')==r['conditional']
def recalc():
 codecheck('analysis-lock')
 main=js('reveal.json')
 z=earned('primary');arithmetic.four(z)
 w=matrices();groups=[tuple(q[:2])for q,v,y in z[::4]]
 for m,c,p in [('DH',4083,[168,50,58,47,64]),('DV',3336,[161,66,53,17,56])]:
  assert int(reduce4(w[m,'prior',4,64]).sum())==c
  assert [int(reduce4(w[m,'prior32',i,64]).sum())for i in range(5)]==p
 check_tables(w)
 rng=np.random.default_rng(933401)
 hist=np.zeros((5000,2048),'i4')
 for layer in range(8):
  for j,row in enumerate(rng.integers(0,256,(5000,256))):hist[j,layer::8]=np.bincount(row,minlength=256)
 assert (hist.sum(1)==2048).all()
 return {tag:delta(w[x,'primary',4,64],w[y,'primary',4,64],main[tag],groups,hist)for tag,x,y in [('primary','DH','B0'),('secondary','T','BS')]}
if __name__=='__main__':
 with job('second-count'):
  data=recalc()
  put('recount.json',dict(at=now(),main=fh('reveal.json'),check=data))
  print(data)
