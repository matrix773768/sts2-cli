"""Light archive re-reader. No project imports, no simulator or cached Python modules.
Run from either release tree or the prepublication workspace. Only numpy is required."""
import csv,json,hashlib,gzip,math
from pathlib import Path
from collections import Counter,defaultdict
import numpy as np
Z=Path(__file__).resolve().parent
D=Z.parents[1]/'docs'/Z.name if Z.parent.name=='experiments'else Z
def data(n):
 f=D/n;return json.loads(gzip.decompress(f.read_bytes())if n.endswith('.gz')else f.read_bytes())
def triples(k):
 z=data(k);return [dict(zip(z['columns'],v,strict=True))for v in z['rows']]
def rows(n):
 with (D/n).open(encoding='utf-8-sig')as f:return list(csv.DictReader(f))
def equal(x,y):
 assert math.isclose(x,y,abs_tol=1e-9,rel_tol=1e-10),(x,y)
def intervals(ref,a,b):
 assert np.allclose([ref['point'],ref['low'],ref['high']],[a,*np.percentile(b,[2.5,97.5])],rtol=1e-10,atol=1e-9),ref
def bootstrap(g,seed):
 # Construct replicate multiplicities instead of copying donor rows.
 rng=np.random.default_rng(seed);out=np.zeros((10000,len(g)),dtype=np.int32)
 for role in sorted(set(g)):
  ix=np.where(np.array(g)==role)[0];n=len(ix)
  u=rng.integers(n,size=(10000,n))
  out[:,ix]=np.bincount((u+n*np.arange(10000)[:,None]).ravel(),minlength=10000*n).reshape(10000,n)
 assert (out.sum(axis=1)==len(g)).all()
 return out
def main():
 assert __debug__
 cfg=data('protocol.json');z=data('results.json');keys=cfg['methods']['keys'];name=cfg['methods']['A']
 selected=[r for r in rows('dev.csv')if int(r['n'])==128 and r['arm'].startswith('A')and not int(r['missing'])and float(r['winD'])>=-.005 and float(r['hpD'])>=-.25]
 assert bool(selected)==cfg['methods']['nominated']
 assert (min(selected,key=lambda v:(float(v['meanCPU']),-int(v['arm'][1:])))['arm']if selected else 'A48')==name
 for k,h in cfg['code'].items():assert hashlib.sha256((Z/k).read_bytes()).hexdigest()==h
 # Match the hash-bound condition ledger against independent per-step arrays.
 tally=Counter();cost={(v['tag'],v['arm']):v for v in rows('cost.csv')}
 for tag in sorted({x[0]for x in cost}):
  v=data('log-'+tag+'.gz');fields=v['columns']
  total=defaultdict(Counter);time=defaultdict(list)
  for i,k,g in v['values']:
   for f in g:
    if not f:continue
    a=np.asarray(f,dtype=np.int64);assert a.shape[1]==len(fields)
    assert np.all(a[:,fields.index('open')]<=192)and np.all(a[:,fields.index('legal')]>=a[:,fields.index('tried')])
    total[k].update(dict(zip(fields,a.sum(axis=0).tolist())));total[k]['roots']+=len(f)
    total[k]['ok']+=1;time[k].extend(a[:,fields.index('nanos')].tolist())
  for k,c in total.items():
   m=cost[tag,k];tally.update(roots=c['roots'],fights=c['ok'])
   for p,q in [('roots','roots'),('ok','ok'),('open','open'),('protected','rescue'),('light','light'),('deep','deep'),('direct','instant')]:
    assert c[p]==int(m[q]or 0),(tag,k,p,c[p],m[q])
   equal(np.median(time[k]),float(m['rootMedian']));equal(np.quantile(time[k],.95),float(m['rootP95']))
   b=[x for x in rows('blocks.csv') if (x['tag'],x['arm'])==(tag,k)]
   equal(sum(float(x['cpu'])for x in b),float(m['cpu']))
   equal(c['ok']/sum(float(x['wall'])+float(x['reader'])for x in b),float(m['completeRate']))
   assert int(m['cert_combat']or 0)==0
   assert int(m['cert_submitted']or 0)+int(m.get('cert_rejected')or 0)==int(m['cert_samples']or 0)
 rr=triples('root-data.gz')
 for k in keys:
  src=[a for a in rr if a['arm']==k];v=z['roots'][k];assert v['roots']==len(src)
  d=[r['pBest']-r['best']for r in src if r['pBest'] is not None and r['best'] is not None]
  assert v['comparable']==len(d)
  equal(v['near'],sum(x<=.5 for x in d)/len(d))
  equal(v['recall'],sum(t['recall']for t in src)/len(src))
  equal(v['save'],1-sum(t['native']for t in src)/sum(t['pOpen']for t in src))
  assert v['lost']==sum(a['pWin']and not a['winPath']for a in src)
 panel=triples('dev-data.gz')
 for ref in z['high']:
  a=[v for v in panel if v['arm']==ref['arm']and v['i']<32 and v['highTop']is not None]
  assert len(a)==ref['ref'] and sum(v['best']is not None and v['best']>=v['highTop']-.5 for v in a)==ref['hit']
 x=rows('donor.csv');d={(int(v['i']),v['arm']):v for v in x}
 assert len(d)==len(x)==cfg['m']*len(keys)
 g=[d[i,'P']['role']for i in range(cfg['m'])]
 assert g.count('L')==g.count('P')==cfg['m']//2
 b=bootstrap(g,cfg['seed'])
 if not z['fights']['missing']:
  for pair,r in z['fights']['pairs'].items():
   a,h=pair.split('-')
   for m,u in r['stats'].items():
    arr=np.array([[float(d[i,k][m])for i in range(len(g))]for k in (a,h)]).T
    ma,mb=arr.mean(axis=0);vals=(b@arr)/len(g)
    equal(u['treat'],ma);equal(u['ref'],mb)
    intervals(u['diff'],ma-mb,vals[:,0]-vals[:,1])
    if 'ratio'in u:intervals(u['ratio'],ma/mb,vals[:,0]/vals[:,1])
  tally['reps']=len(b)
 else:
  assert not z['passScreen'] # unresolved contrasts require paired raw subsetting
 assert all(z['gate'].values())==z['passScreen']
 e=data('deep-exclude.gz')['rows']
 assert all(int(m)%(2**32)==low for s,m,low in e)
 roster=data('roster.gz');idx={s:(m,l)for s,m,l in e}
 assert all(idx[v['seed']]==(int(v['master']),v['low32'])for group in roster['worlds'].values()for v in group)
 tally.update(registry=len(e),donors=len(g),passes=int(z['passScreen']))
 print('PASS',dict(tally));return tally
if __name__=='__main__':main()
