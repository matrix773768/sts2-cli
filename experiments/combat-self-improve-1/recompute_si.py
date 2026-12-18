"""Independent reanalysis. Requires NumPy and committed results only."""
from pathlib import Path
import collections,os,json,gzip,csv
os.environ.update(OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',OMP_NUM_THREADS='1')
import numpy as np
P=Path(__file__).resolve().parent/'results'
W='26121803-W40-TD'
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
def diff(a,b):
    x=a['hp'];y=b['hp'];k=x-y
    assert (x>0)==a['win'] and (y>0)==b['win']
    return np.array([k,(x>0)-(y>0),x>0==y,y>0==x,k if x*y else 0,x if not y else 0,-y if not x else 0,
        a['drinks']-b['drinks'],a['tail']-b['tail'],a['fairy']-b['fairy'],a['first']!=b['first'],a['tape']!=b['tape'],a['low']-b['low']],float)
def name(tag,h,seed):
    return W if tag=='W' else ('U' if h==1 else tag)+('%02d-%d'%(h,seed))
def one(scores,g,seeds):
    n=scores['ancestors'];d=grouped('anon.json.gz');draws=dist(n,26121991)
    cols='hp win rescue loss both gain cost drinks tail fairy first tape low'.split()
    cols+=[f'{m}{j+1}' for m in ('hp','win') for j in range(len(seeds))]
    for label,t in scores['paired'].items():
        codes=('S-F' if label=='common' else label).split('-')
        def key(code,s):return name(code[0],1 if code=='U' else (g//2 if code.endswith('m') else g),s)
        pts=[];clouds=[]
        for room in ['Elite','Boss']:
            values=np.zeros((n,len(cols)));include=np.zeros(n)
            for (r,i),records in d.items():
                if r!=room or (label=='common' and len(records)!=1+5*len(seeds)):continue
                try:
                    ex=[]
                    for s in seeds:
                        a,b,*c=[records[key(z,s)] for z in codes]
                        v=diff(a,b)
                        if c:v=v-diff(*c)
                        ex.append(v)
                except KeyError:continue
                mat=np.array(ex)
                values[i]=np.r_[np.average(mat,axis=0),mat[:,0],mat[:,1]]
                include[i]=1
            assert int(include.sum())==t['per_room'][room]
            pts.append(values[include>0].mean(0))
            clouds.append(draws@values/(draws@include)[:,None])
        for room,point,cloud in zip(['Elite','Boss','balanced'],[*pts,np.mean(pts,axis=0)],[*clouds,np.mean(clouds,axis=0)]):
            z=t['intervals'][room]
            equal(point,[z[k]['mean'] for k in cols])
            equal(np.quantile(cloud,[.025,.975],axis=0),[[z[k][v] for k in cols] for v in ['lo','hi']])
    for row in table('paired.csv'):
        v=scores['paired'][row['contrast']]['intervals'][row['room']][row['metric']]
        for k in ('mean','lo','hi'):equal(float(row[k]),v[k])
    dev=grouped('dev-anon.json.gz')
    for row in table('curves.csv'):
        k=row['contrast'].split('-');h=int(row['gen']);vs=[]
        for (r,i),rec in dev.items():
            if row['room']!=r:continue
            try:vs.append([diff(*(rec[name(code,h,s)] for code in k)) for s in seeds])
            except KeyError:pass
        assert int(row['n'])==len(vs)
        equal(np.mean(vs,axis=(0,1)),[float(row[c]) for c in cols[:13]])
def whole(t,g,s):
    rows=collections.defaultdict(dict)
    for v in table('whole.csv'):rows[int(v['id'])][v['name']]=v
    assert len(rows)==t['n']
    mult=dist(len(rows),26121992)/len(rows)
    for l,nums in t['totals'].items():
        for stat,total in nums.items():assert sum(int(q[name(l,g,s)][stat]) for q in rows.values())==total
    for label,p in t['pairs'].items():
        a,b=[name(k,g,s) for k in label]
        for k,z in p['intervals'].items():
            dif=np.array([int(rec[a][k])-int(rec[b][k]) for rec in rows.values()])
            equal(np.mean(dif),z['mean'])
            equal(np.quantile(mult@dif,[.025,.975]),[z['lo'],z['hi']])
            if k in p['flips']:assert p['flips'][k]==[int((dif>0).sum()),int((dif<0).sum())]
def main():
    cfg=json.loads((P/'lock.json').read_bytes())
    scores=json.loads((P/'scores.json').read_bytes())
    g=cfg['tier']['g'];seeds=list(range(26121901,26121901+cfg['tier']['seeds']))
    assert scores['seeds']==seeds and scores['g']==g
    one(scores,g,seeds)
    whole(scores['whole'],g,seeds[0])
    print('Recomputed curves, all paired estimates, intervals, transfer and flips',scores['paired']['S-F']['intervals']['balanced']['hp'])
if __name__=='__main__':main()
