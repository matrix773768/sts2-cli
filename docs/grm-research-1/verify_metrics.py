"""Independent reconstruction of the reported statistics from the signed raw answer arrays."""
from verify_release import *
import numpy as np
from itertools import chain
def verify(x,d):
    from api import Question,EMPTY,REL,RED,GUARD,DOMAIN
    from splits import tags,key,phase
    signal=read(x/'revealed.json')
    cfg=read(x/'freeze.json');arms=cfg['arms']
    h=d/'accept'
    scores=read(h/'scores.json')
    v=read(d/'vault/data.gz')
    assert digest(d/'vault/data.gz')==read(x/'plan.json')['vault']['data']
    training=read(d/'visible/training.gz')
    train={key(q)for _,q,*_ in training}
    assert all(not any(tags(q))for _,q,*_ in training)
    keys=sorted(v['panel'])
    start=[];sizes=[]
    core=[];early=[];sets={};tagmap=defaultdict(list)
    for k in keys:
        rows=v['panel'][k]
        start.append(sum(sizes));sizes.append(len(rows));indices=np.arange(start[-1],sum(sizes))
        if k.startswith(('early|','late|')):
            assert len(rows)==160
            core.append(indices)
            if k.startswith('early|'):early.extend(indices)
            for i,(q,w,y)in zip(indices,rows):
                holes,dev=tags(q)
                assert key(q)not in train and not dev and len(holes)in (1,2)
                name=holes[0] if len(holes)==1 else 'two-'+'.'.join(sorted(''.join(a for a in e if not a.isdigit()) for e in holes))
                assert k==('early|'if phase(Question(*q))==0 else 'late|')+name
                for tag in (REL[q[3]],GUARD[q[4]],DOMAIN[q[5]],RED[q[6]],'empty'if y==EMPTY else'nonempty'):tagmap[tag].append(i)
        else:assert all(key(q)in train for q,w,y in rows)
        sets[k]=indices
    keys_core=[k for k in keys if k.startswith(('early|','late|'))]
    assert len(core)==66
    c=np.stack(core)
    splits={'early':np.array(early),'familiar':sets['familiar|seen'],'fresh':sets['fresh|seen']}
    first=sum(sizes)
    metric_files={}
    for name in ['exam-adapt','exam-cells','exam-transitions','exam-histories','exam-interventions','exam-paired','exam-recount','exam-slices','exam-failures','exam-by-seed','exam-dose','exam-recognized','exam-inference','report-weighting']:
        metric_files[name]=digest(x/f'tables/{name}.csv')
    def fetch(a,s,t,name='general'):
        k='scored/%s/%d/%d/%s.npz'%(a,s,t,name)
        assert scores['files'][k]==digest(h/k)
        with np.load(h/k,allow_pickle=False)as z:return z['hit'],z['m']
    def diff(a,b):
        # Quadrants counted by binary code, not set operations.
        table=np.bincount((a.astype(int)*2+b).ravel(),minlength=4)
        return dict(neither=table[0],gained=table[1],lost=table[2],retain=table[3])
    def same(row,expected):
        for k,vv in expected.items():assert int(row[k])==vv,(row,k,vv)
    def compare(value,ref):assert np.isclose(float(value),ref,atol=1e-9,rtol=1e-12),(value,ref)
    def rows(name):return csvs(x,'exam-'+name)
    grids={};codes={};dest={};total=0
    for a in arms:
        for s in cfg['seeds']:
            for step in cfg['steps']:
                r,m=fetch(a,s,step)
                grids[a,s,step]=r;total+=len(r)
                codes[a,s,step]=Counter(map(int,m[c,1].ravel()))
                assert len(r[first:])==1152*4
                assert not (r&(m[:,1]!=0)).any()
        dest[a]=np.stack([grids[a,s,cfg['steps'][-1]][c]for s in cfg['seeds']])
        compare(signal['arms'][a]['core'],dest[a].mean()*100)
    def select(r):
        return grids[r['arm'],int(r['seed']),int(r.get('step',cfg['steps'][-1]))]
    for r in rows('slices'):
        ix=tagmap[r['cut']];same(r,dict(hit=select(r)[ix].sum(),n=len(ix)))
    for r in rows('by-seed'):
        g=select(r)
        compare(r['four'],100*g[first:].reshape(-1,4).all(1).mean())
        compare(r['core'],100*g[c].mean())
        for k,ix in splits.items():compare(r[k],g[ix].mean()*100)
    masks=defaultdict(list)
    for i,key0 in enumerate(sorted(v['pairs'])):
        for j,(pairs,modes)in enumerate(v['pairs'][key0]):
            m=modes[1];p=i*192+j
            masks['four|'+key0].append(p)
            masks['signal'if m[0]==-1 else'spare'if m[1]==17 else 'column'].append(p)
    for r in rows('interventions'):
        g=select(r)[first:].reshape(-1,4)[masks[r['group']]]
        same(r,dict(n=len(g),changed=g[:,:2].all(1).sum(),stable=g[:,2:].all(1).sum(),four=g.all(1).sum(),individual=g.sum()))
    for r in rows('failures'):
        f=codes[r['arm'],int(r['seed']),int(r['step'])];assert f.pop(int(r['code']))==int(r['count'])
    assert not any(codes.values())
    for r in rows('transitions'):
        seeds=cfg['seeds']if r['seed']=='all'else [int(r['seed'])]
        t,u=[np.concatenate([grids[r['arm'],s,int(r[m])][splits[r['panel']]]for s in seeds])for m in ['first','second']]
        same(r,dict(n=len(t),pre=t.sum(),post=u.sum(),**diff(t,u)))
    hist=Counter((a,k,''.join(str(int(grids[a,s,t][j]))for t in cfg['steps']))for a in arms for s in cfg['seeds']for k,y in splits.items()for j in y)
    assert hist==Counter({(r['arm'],r['panel'],r['bits']):int(r['count'])for r in rows('histories')})
    for r in rows('paired'):
        i=keys_core.index(r['structure'])
        a,b=dest['flat'][:,i],dest[r['arm']][:,i]
        same(r,dict(n=a.size,pre=a.sum(),post=b.sum(),**diff(a,b)))
    for a in arms[1:]:
        effect=dest[a].astype(int)-dest['flat'].astype(int)
        record=signal['improvement'][a]
        compare(record['delta'],effect.mean()*100)
        z=effect.sum(0).astype(float)*(100/len(cfg['seeds']))
        rng=np.random.default_rng(299713)
        boot=np.zeros(5000)
        for p in z:
            ix=rng.integers(0,160,(5000,160))
            boot+=np.take(p,ix).sum(1)/(66*160)
        alt=z.mean(1)[rng.integers(0,66,(5000,66))].mean(1)
        for k,y in [('world',boot),('family',alt)]:
            for field,f in [('lo',.025),('hi',.975)]:compare(record[k][field],np.quantile(y,f))
        vals=[np.delete(z,j,0).mean()for j in range(66)]
        compare(record['jackknife'][0],min(vals));compare(record['jackknife'][1],max(vals))
        for observed,u in zip(record['seeds'],effect,strict=True):compare(observed,u.mean()*100)
    # Independent aggregation from the predetermined block lengths in each word's challenge.
    groups=['solo','other','score','cover','later']
    seen={}
    stored=rows('adapt')
    curves=defaultdict(list)
    for row in stored:
        a,s,t,w,n=row['arm'],int(row['seed']),int(row['step']),row['word'],int(row['n'])
        q,meters=fetch(a,s,t,f'w{w}-{n}')
        assert len(q)==724 and list(v['adapt'][w])==['support',*groups]
        assert all(not any(tags(x[0]))and key(x[0])not in train for x in chain.from_iterable(v['adapt'][w].values()))
        total+=len(q)
        by=q[:640].reshape(5,128).mean(1)*100
        checked=dict(zip(groups,by))
        checked.update(overall=by.mean(),common=by[:3].mean(),old=100*q[640:720].mean(),familiar=100*q[-4:].mean())
        for k,val in checked.items():compare(row[k],val)
        curves[a,t,n].append(checked)
        seen[a,s,t,w,n]=q
    assert len(seen)==len(stored)==1512 and total==scores['rows']==signal['verified']
    for v0 in rows('dose'):
        u=curves[v0['arm'],int(v0['step']),int(v0['n'])]
        assert len(u)==42
        for k in u[0]:compare(v0[k],np.mean([z[k]for z in u]))
    for r in signal['adaptation']:
        rates=[]
        for n in cfg['doses']:rates.append(float(np.mean([a[r['metric']]for a in curves[r['arm'],r['step'],n]])))
        assert list(map(lambda x:round(x,4),rates))==r['rates']
        assert next((n for n,r0 in zip(cfg['doses'],rates)if r0>=90),'NA')==r['minimum']
    for category in ['recall','common-errors']:
        for r in rows(category):
            a,s,w,n=r['arm'],int(r['seed']),r['word'],int(r['shots'])
            p=r['part']
            k=slice(0,640)if p=='all_new'else slice(0,384)if p=='basic'else slice(640,720)if p=='early'else slice(720,724)if p=='familiar'else slice(128*groups.index(p),128*(groups.index(p)+1))
            def look(t,dose):return seen[a,s,t,w,dose][k]
            if category=='recall':
                t=int(r['step']);g0,g1=look(t,0),look(t,n)
            else:
                keep=np.flatnonzero((look(2048,0).astype(int)+look(12288,0))==0)
                g0,g1=look(2048,n)[keep],look(12288,n)[keep]
            same(r,dict(n=len(g0),pre=g0.sum(),post=g1.sum(),**diff(g0,g1)))
    return dict(rows=total,grid=len(grids),adaptive=len(seen),tables=metric_files,bootstraps_per_contrast=5000,forecast=digest(h/'predictions.json'),score=digest(h/'scores.json'),artifact=digest(x/'revealed.json'),verifier=digest(x/'verify_metrics.py'))
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Do not use -O')
    options=argparse.ArgumentParser()
    options.add_argument('--data',type=Path,default=default_data(HERE))
    a=options.parse_args()
    proof=verify(HERE,a.data)
    assert proof==read(HERE/'statistics-verified.json')
    print('OK',proof['rows'],proof['grid'],proof['adaptive'])
