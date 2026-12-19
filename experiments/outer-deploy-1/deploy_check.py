"""Independent NumPy reference. No game access or scheduling.
python -B deploy_check.py --test
python -B deploy_check.py roster.csv results.csv
roster.csv contains world. results.csv uses world,L,S,V,M,N,D, with values 0/1/?.
"""
import csv,json,sys
import numpy as np
ARMS=list('LSVMND')

def choose(raw,legacy):
    # Slots: three displayed cards plus skip. Enemy order: 3 local elites, revealed boss.
    a=np.asarray(raw,dtype=np.float64)
    if a.shape!=(3,4,4) or not np.isfinite(a).all() or type(legacy)!=int or legacy not in range(4):
        raise ValueError('input contract')
    loss=(a[:,:3,:].mean(axis=1)+a[:,3,:]).mean(axis=0)/2
    tied=np.flatnonzero(loss==loss.min())
    return int(legacy if legacy in tied else tied[0]),loss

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
    ok=np.isfinite(a)&np.isfinite(b)
    d=(a-b)[ok]
    stats=dict(assigned=len(a),complete=len(d),rescues=int((d>0).sum()),losses=int((d<0).sum()),
        roster_pp=[float(100*(np.nan_to_num(a,nan=x)-np.nan_to_num(b,nan=1-x)).mean()) for x in (0.,1.)])
    if len(d):
        u,c=np.unique(d,return_counts=True)
        sim=np.random.Generator(np.random.PCG64(20261219)).multinomial(len(d),c/len(d),size=20000)
        stats.update(diff_pp=float(100*d.mean()),pct=[float(100*x[ok].mean()) for x in [a,b]],
            bootstrap95_pp=np.percentile((sim@u)*100/len(d),[2.5,97.5]).tolist(),constant=bool(len(u)==1))
    return stats

def report(roster,results):
    if set(roster)!=set(results):raise ValueError('roster mismatch')
    cols=dict(zip(ARMS,np.asarray([results[w] for w in roster],float).T))
    return {a+'-'+b:paired(cols[a],cols[b]) for a,b in ('ML','VL','NL','DL','SL','MV','MS','MN')}

def test():
    from tempfile import TemporaryDirectory
    from pathlib import Path
    x=np.zeros((3,4,4))
    assert choose(x,3)[0]==3
    x[:,:3]=[3,0,4,4]
    x[:,3]=[0,4,1,2]
    i,v=choose(x,3)
    assert i==0
    np.testing.assert_allclose(v,[1.5,2,2.5,3])
    assert choose(x[:,[2,0,1,3]][:,:,[2,1,0,3]],3)[0]==2
    x[0,0,0]=np.nan
    try: choose(x,1)
    except ValueError: pass
    else: raise AssertionError('nan')
    with TemporaryDirectory() as td:
        r=Path(td)/'r.csv'
        f=Path(td)/'f.csv'
        r.write_text('world\nw1\nw2\nw3\n')
        f.write_text('world,L,S,V,M,N,D\nw3,0,0,0,?,0,0\nw2,1,0,1,0,1,1\nw1,0,1,?,1,1,0\n')
        a=read(r,[])
        b=read(f,ARMS)
        s=report(a,b)['M-L']
        assert s['rescues']==s['losses']==1 and s['diff_pp']==0
        np.testing.assert_allclose(s['roster_pp'],[0,100/3])
        del b['w3']
        try:report(a,b)
        except ValueError:pass
        else:raise AssertionError('roster')
    print('OK')
if __name__=='__main__':
    if sys.argv[1:]==['--test']:test()
    else:print(json.dumps(report(read(sys.argv[1],[]),read(sys.argv[2],ARMS)),indent=2,allow_nan=False))
