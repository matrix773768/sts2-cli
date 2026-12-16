"""Read-only reference for OUTER-REPLAY-11. No native games or training.
Python 3.10+, NumPy. Run without -O. See the handoff for the NPZ schema.
"""
import argparse, gzip, hashlib, itertools, json
from functools import lru_cache
from pathlib import Path
import numpy as np

paths = np.array(list(itertools.product(range(4),repeat=3)))
indicator = (paths[:,:,None] == np.arange(4)).reshape(64,12).astype(np.int64)
digits = np.array([16,4,1])
pairs = np.array(list(itertools.combinations(range(8),2)))

@lru_cache(None)
def squares():
    rows = list(itertools.permutations(range(4)))
    tables = np.array([r for r in itertools.product(rows,repeat=4)
                       if all(len(set(col)) == 4 for col in zip(*r))])
    assert tables.shape == (576,4,4)
    masks = (tables.reshape(576,1,16,1) + np.arange(8)[None,:,None,None])%4 == np.arange(4)
    return masks.reshape(576,8,64).astype(np.int64)

def lottery(world):
    # Independent of results. One common plan for both enemies and folds.
    def draw(name, n):
        for i in itertools.count():
            data = f"rp11/{name}/{world}/{i}".encode("utf-8")
            x = int.from_bytes(hashlib.sha256(data).digest(),"big")
            if x < (1<<256)//n*n:
                return x%n
    return draw("square",576), draw("keypair",28)

def pick(totals):
    # Equal counts per action. The result need not belong to the sampled cells.
    return (totals @ indicator).reshape(*totals.shape[:-1],3,4).argmin(-1) @ digits

def choose(y, world):
    """One discovery fold, 8 keys x 64 actions. No validation input."""
    assert y.shape == (8,64) and np.isfinite(y).all()
    s = y.sum(0)
    additive = (s @ indicator) @ indicator.T  # 16 times additive sum, up to a constant
    a, b = lottery(world)
    masks = squares()
    L = pick(masks[:,0,:]*s)
    R = pick((masks*y[None]).sum(1))
    M2 = pick(y[pairs].sum(1))
    z = dict(M8=pick(s), X8=s.argmin(), L8=L, R8=R, M2=M2,
             L8_one=L[a], R8_one=R[a], M2_one=M2[b])
    for i in (1,2,3):
        z[f"S{i*25}"] = ((4-i)*additive+16*i*s).argmin()
    return z

def effects(t):
    mu = t.mean()
    add = ((t @ indicator) @ indicator.T)/16 - 2*mu
    return np.stack([t,add,t-add])

def block(y,d,h,w):
    """y,d have axes fold, key, leaf. Uniformly average selected outcomes."""
    output = {}
    for f in range(2):
        choices = choose(y[f],w)
        choices.update(history=h, skip=63, random=np.arange(64))
        valid = effects(y[1-f].mean(0))
        design = effects(y[f].mean(0))
        v = np.vstack((valid,100*d[1-f].mean(0),design))
        for k,idx in choices.items():
            output.setdefault(k,[]).append(v[:,np.atleast_1d(idx)].mean(1))
    return {k:np.stack(v) for k,v in output.items()}

contrasts = [('M8','X8'), ('M8','history'), ('L8','M2'), ('L8','M8'),
             ('L8','history'), ('R8','history'), ('R8','M2'), ('L8','R8'), ('L8_one','M2_one'),
             ('L8_one','history'), ('R8_one','history'), ('M2_one','history'),
             ('X8','history'), ('M8','random'), ('M8','skip'),
             *[(f'S{i}','M8') for i in (25,50,75)]]

def panel(data):
    y,d,h,w = [np.asarray(data[k]) for k in ('loss','dead','history','world')]
    n = len(w)
    assert n>=2 and y.shape == d.shape == (n,2,2,8,64)
    assert w.shape == (n,) and w.dtype.kind=='U' and len(set(w))==n
    assert h.shape==(n,) and h.dtype.kind in 'iu' and np.all((h>=0)&(h<64))
    assert np.isin(d,[0,1]).all() and np.isfinite(y).all()
    assert np.max(np.abs(y))<1e6 and np.array_equal(y,np.rint(y))
    y = y.astype(np.float64)
    result = {"n":n,"world":w.tolist(),"designs":[lottery(x) for x in w]}
    boot=np.random.Generator(np.random.PCG64(110001)).integers(n,size=(10000,n))
    group = {k:[] for k in ('separate','shared','elite','boss')}
    for i in range(n):
        e,b = [block(y[i,j],d[i,j],h[i],w[i]) for j in range(2)]
        group['elite'].append(e)
        group['boss'].append(b)
        group['separate'].append({k:(e[k]+b[k])/2 for k in e})
        group['shared'].append(block(y[i].mean(0),d[i].mean(0),h[i],w[i]))
    for name, rows in group.items():
        table = {}
        for a,b in contrasts:
            diff=np.array([row[b]-row[a] for row in rows])
            avg=diff.mean((0,1))
            worlds=diff[:,:,0].mean(1)
            assert np.allclose(diff[:,:,0],diff[:,:,1]+diff[:,:,2])
            table[a+"-"+b] = dict(gain_hp=avg[0],death_pp=-avg[3],
                ci95=np.quantile(worlds[boot].mean(1),[.025,.975]).tolist(),
                directions=diff[:,:,0].mean(0).tolist(), by_world=worlds.tolist(),
                validation_add_residual=avg[1:3].tolist(),
                discovery_total_add_residual=avg[4:].tolist())
        result[name]=table
    return result

def read_rp10(path):
    """Historical smoke test only. Refuse incomplete or duplicate leaves."""
    def read(name):
        with gzip.open(path/(name+'.json.gz'),'rt',encoding='utf-8') as f:
            return json.load(f)
    db=read('held')['roots']['db']
    arr={}
    for f in 'AB':
        for item in read('observations-'+f)['blocks']:
            q,e,dep=item['key']
            if dep!=3:
                continue
            role=0 if e.endswith('_ELITE') else 1
            assert e.endswith(('_ELITE','_BOSS')),e
            m=np.full((8,64,2),np.nan)
            for shard in item['shards']:
                task=shard['task']
                if task['depth']!=3:
                    continue
                for r in shard['rows']:
                    ix=int(digits @ task['moves'][r['a']])
                    assert np.isnan(m[r['k'],ix,0])
                    m[r['k'],ix]=[r['net'],1-r['won']]
            assert np.isfinite(m).all() and (q,role,f) not in arr
            arr[q,role,f]=m
    roots=sorted({q for q,_,_ in arr})
    x=np.array([[[arr[q,r,f] for f in 'AB'] for r in range(2)] for q in roots])
    return dict(loss=x[...,0],dead=x[...,1],world=np.array([str(db[q]['seed']) for q in roots]),
                history=np.array([digits @ [m['history'] for m in db[q]['menus']] for q in roots]))

def selftest():
    m=squares()
    assert (m.sum(2)==16).all() and (m.sum(1)==2).all()
    for i,j in itertools.combinations(range(3),2):
        assert ((m[:,0] @ np.eye(16)[4*paths[:,i]+paths[:,j]])==1).all()
    rng=np.random.default_rng(11)
    raw=rng.integers(-90,91,(8,64))
    for y in (np.zeros((8,64)), raw):
        z=choose(y,"test")
        for i in (0,91,575):
            mask=m[i,0].astype(bool)
            for name,g in [('L8',y.sum(0)*mask),('R8',(m[i]*y).sum(0))]:
                direct=sum(int(np.argmin([g[paths[:,j]==a].sum() for a in range(4)]))*digits[j] for j in range(3))
                assert z[name][i]==direct
            other=y.copy()
            other[:,~mask]+=10000
            assert pick(other.sum(0)*mask)==z['L8'][i]
            other=y.copy()
            other[m[i]==0]-=10000
            assert pick((m[i]*other).sum(0))==z['R8'][i]
    for a in range(64):
        z=choose(np.tile((paths!=paths[a]).sum(1),(8,1)),"test")
        assert all(np.all(idx==a) for idx in z.values())
    assert np.allclose(effects(raw.sum(0))[2]@indicator,0)
    print("Self-test passed.")

if __name__=='__main__':
    p=argparse.ArgumentParser()
    g=p.add_mutually_exclusive_group()
    g.add_argument('--rp10',type=Path)
    g.add_argument('--npz',type=Path)
    p.add_argument('--out',type=Path)
    args=p.parse_args()
    if not __debug__:
        raise RuntimeError("Do not disable assertions")
    selftest()
    if args.rp10 or args.npz:
        data=read_rp10(args.rp10) if args.rp10 else np.load(args.npz,allow_pickle=False)
        report=panel(data)
        if args.rp10:
            assert report['n']==24
            for name,expected in [('M8-X8',.859375),('M8-history',1.71875),
                                  ('L8-history',1.4375),('L8-M2',.4036),('R8-history',1.4167)]:
                assert abs(report['separate'][name]['gain_hp']-expected)<.0001
        for typ in ('separate','shared'):
            for name,row in report[typ].items():
                print(typ,name,round(row['gain_hp'],5),np.round(row['ci95'],4),round(row['death_pp'],4))
        if args.out:
            with args.out.open('x',encoding='utf-8') as fp:
                json.dump(report,fp,indent=2,allow_nan=False)
