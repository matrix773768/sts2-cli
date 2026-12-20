"""Read-only arithmetic reference. No simulator, asset writer, training or network."""
from pathlib import Path
import argparse, csv, gzip, hashlib, json, math
from collections import defaultdict, Counter
import numpy as np

# pairs for both protocols, keys, roots PER STAGE, suffix draws, keys per suffix
SIZES = {'micro':(64,1,8,2,2),'S':(256,2,16,3,2),'M':(512,2,32,4,2),
         'L':(945,4,64,5,3),'XL':(945,4,128,6,4),'XXL':(945,8,128,8,4)}
def check(c,msg):
    if not c: raise ValueError(msg)
def budget(seconds=None,rates=None):
    for name,(n,k,r,m,b) in SIZES.items():
        x,y=n*k*4,4*r*m*b*2
        v=dict(tier=name,B=x,G=y,total=x+y)
        if rates is not None:
            check(min(rates)>0 and seconds is not None and seconds>0,'need positive --rates and --seconds')
            t=math.ceil(1.2*(x/rates[0]+y/rates[1]))
            v.update(padded_seconds=t,fits=t<=seconds)
        print(json.dumps(v))
def census(path):
    check(hashlib.sha256(Path(path).read_bytes()).hexdigest()=='7e2f6b06c7ac7c717c7d98a300d7350d243f8f690da18bd8b05b3f1d553ca90c','index identity')
    with gzip.open(path,'rt',encoding='utf8') as f: rows=json.load(f)['rows']
    d=defaultdict(dict)
    for a in rows:
        if a['act']==2 and a['arm'] in ['P','L']:
            w=d[a['seed']];check(a['arm'] not in w,'duplicate');w[a['arm']]=a
    pairs=[(w['L'],w['P']) for w in d.values() if len(w)==2]
    check(len(pairs)==1019 and all(a['enemy']==b['enemy'] for a,b in pairs),'pairs')
    z=Counter((a['win'],b['win']) for a,b in pairs)
    check(z==Counter({(1,1):301,(1,0):164,(0,1):112,(0,0):442}),'victories')
    print('historical pairs',len(pairs),dict(z),Counter(a['enemy'] for a,b in pairs))
def components(y):
    """Independent key sets across menus. y has dimensions menus x keys."""
    y=np.asarray(y,float)
    check(y.ndim==2 and min(y.shape)>=2 and np.isfinite(y).all(),'unbalanced or invalid')
    m,k=y.shape
    c=y.var(axis=1,ddof=1).mean()
    g=y.mean(1).var(ddof=1)-c/k
    return dict(mean=y.mean(),combat=c,menu=g,observed_menu=g+c/k)
def root(x):
    """x is M x K x 2. Within a cell A and B use the same condition."""
    x=np.asarray(x,float)
    check(x.ndim==3 and x.shape[2]==2,'M x K x 2')
    a,b=x[:,:,0],x[:,:,1]
    u,v,w=map(components,(a,b,a-b))
    r={tag+'_'+k:float(z) for tag,o in [('A',u),('B',v),('D',w)] for k,z in o.items()}
    r['menu_saving']=float(u['menu']+v['menu']-w['menu'])
    r['combat_saving']=float(u['combat']+v['combat']-w['combat'])
    d=(a-b).mean(1)
    pairs=np.triu_indices(len(d),1)
    prod=np.sign(d[pairs[0]])*np.sign(d[pairs[1]])
    r.update(reversed_observed=float(np.mean(prod<0)),tie_either=float(np.mean(prod==0)))
    return r
def growth(path):
    # Use exact complete rectangles only. Cross-check coverage with the assignment ledger separately.
    with open(path,encoding='utf-8-sig',newline='') as f:
        groups=defaultdict(dict)
        for q in csv.DictReader(f):
            world=q['root']
            g=groups[world]
            idx=(int(q['m']),int(q['k']))
            check(world and idx not in g,'duplicate')
            g[idx]=(q['stage'],q['horizon'],float(q['A']),float(q['B']))
    check(bool(groups),'no roots')
    lines=defaultdict(list)
    for w,g in groups.items():
        tags={v[:2] for v in g.values()};check(len(tags)==1,'unstable stage/arm')
        tag=tags.pop();m,k=np.max(list(g),axis=0)+1
        check(min(m,k)>=2 and len(g)==m*k,'incomplete')
        x=np.array([[g[i,j][2:] for j in range(k)] for i in range(m)])
        lines[tag].append(root(x))
    for tag,rs in sorted(lines.items()):
        print(json.dumps(dict(stage=tag[0],horizon=tag[1],n=len(rs),
            **{k:float(np.mean([r[k] for r in rs])) for k in rs[0]}),allow_nan=False))
def boss(path):
    # Each row corresponds to one paired world and key with both protocols complete.
    cols='N_L N_P R_L R_P pred_N_L pred_N_P pred_R_L pred_R_P'.split()
    g=defaultdict(dict)
    with open(path,encoding='utf-8-sig',newline='') as f:
        for r in csv.DictReader(f):
            w=g[r['world']];check(r['key'] not in w,'duplicate key')
            w[r['key']]=[float(r[k]) for k in cols]
    check(bool(g) and len(set(map(len,g.values())))==1,'need balanced confirmation matrix')
    x=np.array([list(w.values()) for w in g.values()])
    check(np.isfinite(x).all() and np.all(x[:,:,4:]==x[:,0:1,4:]),'bad values or unlocked predictions')
    a=x.mean(1)
    n,r,pn,pr=(a[:,1::2]-a[:,::2]).T
    y=np.array([n,r,pn,pr,n-pn,r-pr,r-n]).T
    rng=np.random.default_rng(20261220)
    draws=np.concatenate([y[rng.integers(0,len(y),(100,len(y)))].mean(1) for _ in range(50)])
    table=np.vstack([y.mean(0),np.percentile(draws,[2.5,97.5],axis=0)]).T
    print(json.dumps(dict(n=len(y),k=x.shape[1],**dict(zip(
        'N R predicted_N predicted_R N_actual_minus_pred R_actual_minus_pred R_minus_N'.split(),table.tolist())))))
def test():
    a=np.array([[1.,3.],[5.,7.]])
    x=root(np.stack([a,a-2],axis=-1))
    check(x['A_combat']==2 and x['A_menu']==7 and x['D_menu']==x['D_combat']==0 and
          x['D_mean']==2 and x['menu_saving']==14 and x['combat_saving']==4,'shared')
    check(components([[0,2],[0,2]])['menu']==-1,'keep negative estimates')
    x=root(np.stack([a,8-a],axis=-1))
    check(x['reversed_observed']==1 and x['menu_saving']<0,'reversal')
    print('OK')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ['test','budget']:p.add_argument('--'+k,action='store_true')
    for k in ['index','growth','boss']:p.add_argument('--'+k)
    p.add_argument('--seconds',type=int)
    p.add_argument('--rates',nargs=2,type=float)
    a=p.parse_args()
    if a.test:test()
    if a.budget:budget(a.seconds,a.rates)
    if a.index:census(a.index)
    if a.growth:growth(a.growth)
    if a.boss:boss(a.boss)
