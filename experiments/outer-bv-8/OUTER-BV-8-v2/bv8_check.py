"""Run with roster.csv results.csv. The roster includes every assigned world.
For pass, reach and other binary outcomes use a separate results CSV for each.
"""
import csv,json,sys
import numpy as np
ARMS="L F P T".split()

def read(path,fields):
    out={}
    with open(path,encoding='utf-8-sig',newline='') as f:
        rows=csv.reader(f)
        if next(rows)!=['world']+fields: raise ValueError('header')
        for row in rows:
            if (len(row)!=len(fields)+1 or not row[0].strip() or row[0].strip()!=row[0] or
                row[0] in out or any(s not in ('0','1','?') for s in row[1:])):
                raise ValueError('roster or labels')
            out[row[0]]=[np.nan if s=='?' else int(s) for s in row[1:]]
    if not out: raise ValueError('empty')
    return out

def paired(a,b):
    a,b=np.array(a,float),np.array(b,float)
    if not len(a): return dict(assigned=0,complete=0,rescues=0,losses=0,roster_pp=None)
    ok=np.isfinite(a)&np.isfinite(b)
    d=(a-b)[ok]
    stats=dict(assigned=len(a),complete=len(d),rescues=int((d>0).sum()),losses=int((d<0).sum()),
        roster_pp=[float(100*(np.nan_to_num(a,nan=x)-np.nan_to_num(b,nan=1-x)).mean()) for x in (0.,1.)])
    if len(d):
        u,c=np.unique(d,return_counts=True)
        sim=np.random.Generator(np.random.PCG64(20261220)).multinomial(len(d),c/len(d),size=20000)
        stats.update(diff_pp=float(100*d.mean()),pct=[float(100*x[ok].mean()) for x in [a,b]],
            bootstrap95_pp=np.percentile((sim@u)*100/len(d),[2.5,97.5]).tolist(),constant=bool(len(u)==1))
    return stats

PAIRS=[('P','L'),('P','F'),('F','L'),('T','P'),('T','L')]
def report(roster,results):
    if set(roster)!=set(results): raise ValueError('roster mismatch')
    arr=np.asarray([results[w] for w in roster],float)
    common=np.isfinite(arr).all(axis=1)
    def table(a):
        cols=dict(zip(ARMS,a.T))
        return {x+'-'+y:paired(cols[x],cols[y]) for x,y in PAIRS}
    return dict(assigned=len(arr),complete4=int(common.sum()),
                pairs=table(arr),complete4_pairs=table(arr[common]) if common.any() else {})
def test():
    a=report({'a':[],'b':[],'c':[]},{'a':[0,0,1,0],
             'b':[1,0,0,0], 'c':[np.nan,0,1,1]})
    p=a['pairs']['P-L']
    assert a['complete4']==2 and p['rescues']==1 and p['losses']==1
    np.testing.assert_allclose(p['roster_pp'],[0,100/3])
    assert report({'x':[]},{'x':[np.nan]*4})['pairs']['P-L']['complete']==0
    assert report({'x':[]},{'x':[0,1,1,np.nan]})['pairs']['P-L']['diff_pp']==100
    try: report({'y':[]},{'x':[np.nan]*4})
    except ValueError: pass
    else: raise AssertionError('roster')
    print('bv8_check OK')
if __name__=='__main__':
    if sys.argv[1:]==['--test']:test()
    else:print(json.dumps(report(read(sys.argv[1],[]),read(sys.argv[2],ARMS)),indent=2,allow_nan=False))
