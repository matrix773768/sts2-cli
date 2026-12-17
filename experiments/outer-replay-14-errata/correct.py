"""Append-only overlays for RP14. Public CPU reader, no fitting or engine dependency."""
import csv
import gzip
import hashlib
import io
import json
import math
from pathlib import Path
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
OLD = HERE.with_name('outer-replay-14')
P = OLD/'results'
A = HERE.with_name('outer-replay-13a')/'results'
B = HERE.with_name('outer-replay-13b')/'results'
R = HERE.with_name('outer-replay-12')/'results'
DEST = HERE/'results'
CANONICAL = ('world','fold','enemy','path','key')
SOURCE = {
    'RP13A.observed12': (A/'observed12.npz','loss',('world','enemy','fold','path','key')),
    'RP12.panel': (R/'panel.npz','net',CANONICAL),
    'RP13B.held': (B/'held.npz','loss',CANONICAL),
    'RP13B.transfer': (B/'transfer.npz','loss',CANONICAL),
}
PANELS = {'lookback':'transfer','lookback_paired':'transfer','search_margins':'RP12','search_worlds':'RP12'}

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def read(path):
    raw = path.read_bytes()
    return json.loads(gzip.decompress(raw) if path.suffix=='.gz' else raw)

def manifest_checks():
    assert __debug__
    assert sha(P/'manifest.json') == 'd07b7915e1f1612511bebc5b3adf10d2ed789091525235f7b6928aafcbbac090'
    assert sha(A/'manifest.json') == '525aa2f7d7da043b89d66cc85505fc273fa30fbebdd631f0738039eef1da2a02'
    assert sha(B/'manifest.json') == 'a538414febfec28fea35c68fcf9d69b85b92e4ebcbee865f75bb9fa2fc2ea8df'
    assert sha(R/'panel.npz') == '5b66749546b3f6e6b0303b14a3004576fbe5efd55d96c26ba75277a55b848e82'
    for home in (P,A,B):
        for name,digest in read(home/'manifest.json').items():
            assert sha(home/name)==digest, name
    for name,digest in read(P/'sources.json').items():
        assert sha(OLD/name)==digest, name

def normalize(source, loss, dead):
    # The two middle dimensions are both 2. Only the declared producer may resolve them.
    layout = SOURCE[source][2]
    if loss.ndim!=5 or dead.shape!=loss.shape:
        raise ValueError('expected matching five-dimensional loss and death arrays')
    order = tuple(layout.index(k) for k in CANONICAL)
    return loss.transpose(order), dead.transpose(order)

def observations(source):
    path,field,_ = SOURCE[source]
    with np.load(path,allow_pickle=False) as f:
        y,d = normalize(source,f[field],f['dead'])
        return f['world'],y,d

def csvrows(file):
    with file.open(encoding='utf8',newline='') as f:
        return list(csv.DictReader(f))

def dump(rows):
    dst = io.StringIO(newline='')
    writer = csv.DictWriter(dst,fieldnames=list(rows[0]),lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return dst.getvalue().encode()

def overlay(name, fresh):
    old = csvrows(P/(name+'.csv'))
    target = PANELS[name]
    fixed = [r for r in old if r['panel']!=target]
    original = [r for r in old if r['panel']==target]
    assert len(original)==len(fresh)
    for before,after in zip(original,fresh,strict=True):
        for k in ('panel','world','worlds','model','mode','times','effect','left','right'):
            if k in before:assert str(after[k])==before[k], (name,k)
        assert set(after)==set(before)
    # Unaffected records keep the original CSV strings, column order and line endings.
    assert dump(fixed+original)==(P/(name+'.csv')).read_bytes()
    return dump(fixed+fresh)

def lookback(m,names,pred,y):
    vals,_,_ = m.summarize(pred,y,detail=False)
    by = {k:v.mean(-1) for k,v in vals.items()}
    base = dict(panel='transfer',worlds=len(y),times=len(y))
    levels = []
    for j,name in enumerate(names):
        row = dict(**base,model=name)
        row.update({k:v[:,j].mean() for k,v in by.items()})
        for prefix in ('','ensemble_'):
            value = row[prefix+'mse']
            row[prefix+'rmse'] = math.sqrt(value) if value>=0 else ''
        levels.append(row)
    contrasts = []
    for a,b,i,j in m.pairs(names):
        row = dict(**base,left=a,right=b)
        for key in ('mse','common','local','x','ensemble_mse','spread'):
            row[key],row[key+'_lo'],row[key+'_hi'] = m.interval(by[key][:,i]-by[key][:,j])
        contrasts.append(row)
    return levels,contrasts

def search(m,names,pred,world,y,pool):
    # Recompute X and G from all 84 nodes. Never read corrected means from a reference.
    outcomes = y.mean(-1)
    data = {}
    detail = []
    for label in 'ABCD':
        f = pred[:,names.index(pool+'/'+label)].astype(float)
        f = np.concatenate((f,f.mean(1,keepdims=True)),1)
        x = f[...,20:].argmin(-1)
        g = m.greedy(f)
        actions = np.stack((x,g),-1)
        paid = np.take_along_axis(outcomes[:,None],actions[:,:,None],axis=-1)
        for rule,ix in [('single',slice(3)),('ensemble',slice(3,4))]:
            loss = paid[:,ix].mean((1,3))
            same = (x[:,ix]==g[:,ix]).mean((1,2))
            data[label,rule] = loss
            for j,s in enumerate(world):
                detail.append(dict(panel='RP12',world=int(s),model=label,mode=rule,same=same[j],
                                   x1=loss[j,0,0],x2=loss[j,1,0],g1=loss[j,0,1],g2=loss[j,1,1],
                                   saving=(loss[j,:,1]-loss[j,:,0]).mean()))
    margins = []
    for rule in ('single','ensemble'):
        def effect(name,folds):
            vector = folds.mean(1)
            mean,low,high = m.interval(vector)
            margins.append(dict(panel='RP12',mode=rule,effect=name,worlds=len(world),mean=mean,lo=low,hi=high,
                first=folds[:,0].mean(),second=folds[:,1].mean(),positive=int(sum(vector>0)),
                negative=int(sum(vector<0)),ties=int(sum(vector==0)),largest=int(world[vector.argmax()]),
                largest_gain=vector.max(),two_largest_sum=np.sort(vector)[-2:].sum(),
                loo_min=(vector.sum()-vector.max())/(len(world)-1),loo_max=(vector.sum()-vector.min())/(len(world)-1)))
        for label in 'ABCD':
            v = data[label,rule]
            effect(label+'_G_minus_X',v[...,1]-v[...,0])
        a,d = data['A',rule],data['D',rule]
        effect('A_minus_D_at_X',a[...,0]-d[...,0])
        effect('A_minus_D_at_G',a[...,1]-d[...,1])
        effect('D_search_margin_change',(d[...,1]-d[...,0])-(a[...,1]-a[...,0]))
    return margins,detail

def build():
    manifest_checks()
    sys.path.insert(0,str(OLD))
    import metrics14 as m
    world,y,dead = observations('RP13A.observed12')
    assert np.isfinite(y).all() and set(np.unique(dead))=={0,1}
    assert np.all(np.diff(world)>0)
    panel = read(P/'lookback.json')['panels'][1]
    assert hashlib.sha256(world.astype('<i8').tobytes()).hexdigest()==panel['world_hash']
    inputs = read(A/'inputs12.json.gz')
    np.testing.assert_array_equal([t['seed'] for t in inputs],world)
    runs = [v for v in read(P/'protocol.json')['runs'] if v[0] in ('full','half')]
    with np.load(P/'rp12_transfer.npz') as f:
        names,pred = m.readouts(runs,{},f['pred'][:,None],0)
        act = np.stack((f['pred'][...,20:].argmin(-1),m.greedy(f['pred'])),-1)
        np.testing.assert_array_equal(act,f['action'])
    levels,paired = lookback(m,names,pred,y)
    margins,detail = search(m,names,pred,world,y,'full')
    result = {k+'.csv':overlay(k,v) for k,v in zip(PANELS,[levels,paired,margins,detail],strict=True)}
    half,items = search(m,names,pred,world,y,'half')
    result['half_margins.csv'] = dump(half)
    result['half_worlds.csv'] = dump(items)
    result['order.csv'] = dump([dict(position=i,world=int(w),enemy0=inputs[i]['enemies'][0],
                                      enemy1=inputs[i]['enemies'][1]) for i,w in enumerate(world)])
    result['layouts.json'] = (json.dumps(dict(target=CANONICAL,sources={
        name:dict(file=p.relative_to(HERE.parent).as_posix(),sha256=sha(p),loss=field,dead='dead',axes=axes)
        for name,(p,field,axes) in SOURCE.items()}),indent=2)+'\n').encode()
    return result

if __name__=='__main__':
    if len(sys.argv)!=2 or sys.argv[1] not in ('--write','--check'):
        raise SystemExit('choose --write for a new tree, --check for read-only verification')
    result = build()
    if sys.argv[1]=='--write':
        DEST.mkdir(exist_ok=False)
        for name,blob in result.items():
            with (DEST/name).open('xb') as f:f.write(blob)
    for name,blob in result.items():
        assert (DEST/name).read_bytes()==blob,name
    print('OK',len(result),'artifacts, 164 recomputed rows, 220 unaffected rows')
