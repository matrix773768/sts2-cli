"""Independent reanalysis. Requires NumPy and committed results only."""
from pathlib import Path
import collections,os,json,gzip,csv
os.environ.update(OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',OMP_NUM_THREADS='1')
import numpy as np
P=Path(__file__).resolve().parent/'results'
def load(n):return json.loads(gzip.decompress((P/n).read_bytes()))
def table(n):
    with (P/n).open(encoding='utf-8') as f:return list(csv.DictReader(f))
def grouped(name):
    d=collections.defaultdict(dict)
    for x in load(name):
        t=d[x['room'],x['id']]
        assert x['name'] not in t
        t[x['name']]=x
    return d
def equal(x,y):
    assert np.allclose(x,y,atol=1.e-10,rtol=0),(x,y)
def dist(n,seed):
    rng=np.random.default_rng(seed)
    hits=np.zeros((20000,n),np.uint16)
    for pos in range(0,20000,250):
        ix=rng.choice(n,size=(250,n),replace=True)
        np.add.at(hits,(pos+np.arange(250)[:,None],ix),1)
    assert (hits.sum(1)==n).all()
    return hits.astype(float)
def verify():
    scores=json.loads((P/'scores.json').read_text('utf8'))
    a=scores['solo'];ledger=grouped('anon.json.gz');seeds=a['seeds']
    n=a['ancestors'];cloud=dist(n,26121981)
    assert len(ledger)==a['entries'] and sum(map(len,ledger.values()))==a['battles']
    keys='hp win rescue loss same_hp gain cost both_win both_dead tape first drinks cpu full transitions block exhaust block_post exhaust_post'.split()
    cols=keys+[k+str(i+1) for i in range(len(seeds)) for k in ('hp','win')]
    paired=table('paired.csv')
    def get(t,x,s):return t.get(x,t.get(x+'-'+str(s)))
    def diff(l,r):
        h,j=l['hp'],r['hp'];assert (h>0)==l['win'] and (j>0)==r['win']
        return [h-j,(h>0)-(j>0),h>0==j,j>0==h,(h-j) if min(h,j)>0 else 0,h if j==0 else 0,-j if h==0 else 0,
                min(h,j)>0,max(h,j)==0,l['tape']!=r['tape'],l['first']!=r['first'],*[l[k]-r[k] for k in keys[11:]]]
    for pair,q in a['pairs'].items():
        left,right=pair.removeprefix('common_').split('-')
        levels={};present=set();sample=0
        for room in ('Elite','Boss'):
            matrix=np.zeros((n,len(cols)));yes=np.zeros(n)
            for (r,i),t in ledger.items():
                if r!=room or pair.startswith('common_') and len(t)!=len(a['versions']):continue
                both=[(get(t,left,s),get(t,right,s)) for s in seeds]
                if any(l is None or v is None for l,v in both):continue
                m=np.array([diff(l,v) for l,v in both])
                matrix[i]=[*m.mean(0),*m[:,:2].ravel()]
                present.add(i);yes[i]=1;sample+=1
            den=cloud@yes
            assert den.min()>0 and int(yes.sum())==q['n_room'][room]
            levels[room]=(matrix.sum(0)/yes.sum(),(cloud@matrix)/den[:,None])
        assert len(present)==q['ancestors'] and sample==q['n']
        levels['balanced']=tuple((x+y)*.5 for x,y in zip(*levels.values()))
        for r,(h,z) in levels.items():
            t,=[t for t in paired if t['pair']==pair and t['room']==r]
            for j,b in zip(('mean','lo','hi'),[h,*np.quantile(z,[.025,.975],axis=0)]):
                equal(b,[float(t[k+'_'+j]) for k in cols])
                equal(b,[q['est'][r][k][j] for k in cols])
    for t in table('cost_curve.csv'):
        buckets=collections.defaultdict(list)
        for (room,i),arms in ledger.items():
            if t['room'] not in ('balanced',room):continue
            members=[get(arms,t['arm'],s) for s in seeds]
            if all(members):buckets[room].append([[r[k] for k in list(t)[3:]] for r in members])
        equal(np.mean([np.mean(x,axis=(0,1)) for x in buckets.values()],0),[float(t[k]) for k in list(t)[3:]])
    if scores['whole']:
        natural=table('natural.csv')
        for arm,d in scores['whole'].items():
            xs=[v for v in natural if v['name'].split('-')[0]==arm]
            dy=[int(v['clear'])-int(next(z for z in natural if z['id']==v['id'] and z['name']=='W96')['clear']) for v in xs]
            assert (len(xs),dy.count(1),dy.count(-1))==(d['n'],d['rescued'],d['lost'])
            for k in set(d)-{'n','rescued','lost'}:equal(sum(float(x[k] or 0) for x in xs),d[k])
    return dict(contrasts=len(a['pairs']),room_estimates=len(paired),independent_draws=20000,
          rows=a['battles'],paired_entries=len(ledger),ancestors=n,natural=len(scores['whole']))
if __name__=='__main__':
    assert __debug__
    print(verify())
