"""Post-commit scoring of the final developmental joining experiment."""
from bridge_plan import *
from numeric_search import interp
from inverse_domain import assemble
from integer_check import truth_all
def read_source():
    plan=verify_plan()
    manifest=js(B/'committed.json')
    assert manifest['models']==fh(B/'paths.json')and manifest['index']==fh(B/'index.json')
    assert manifest['entries']==fh('tables/bridge-actions.csv')
    assert plan['layout']==fh(B/'sealed.gz') and plan['test']==fh(B/'query.npz')
    parts=unpack(B/'sealed.gz')
    x,y=(np.concatenate([get_np(B/(n+'.npz'))[k]for n in ['support','query']],-1)for k in ['x','y'])
    truth_all((*parts[1],x,y))
    return parts[1][0],x,y,manifest
def score():
    rows,x,y,receipt=read_source()
    hits=defaultdict(list);books=[];measures=[];usage=[];examples=[];tforms=[];starts=[];heads=[]
    sets=defaultdict(list);cells=defaultdict(list);models=[]
    for i,(k,kind,j,_)in enumerate(rows):
        sets[kind].append(i)
        cells[kind,k,j].append(i)
    for w,r in receipt['programs'].items():
        root=B/w
        assert fh(root/'decisions.npz')==r
        sel=get_np(root/'decisions.npz')
        p=get_np(root/'p.npz')
        for n in SHOTS:
            f=p['fragments'][:n]
            books.append(dict(seed=w,practice=n,values=64*n,solved_16=int(p['fit'][:n].sum()),checked=int(p['accepted'][:n].sum()),with_fragment=f.any(1).sum(),size=f.any(0).sum(),copies=f.sum(),unique=' '.join(map(str,np.where(f.any(0))[0]))))
        for t in 'pab':
            rep=js(root/(t+'.json'));assert rep['digest']==fh(root/(t+'.npz'))
            usage.append(dict(seed=w,section=t,rows=256 if t=='p'else 720,network=rep['time'],seconds=rep['elapsed']))
        for t,n in [('a',16),('b',64)]:
            m=get_np(root/(t+'.npz'))
            base=[assemble(path)for path in m['path']]
            original=np.stack([interp(q,a)for q,a in zip(base,x)])
            assert np.array_equal(m['fit'],(original[:,:n]==y[:,:n]).all(1))
            for key,ids in sel.items():
                if key[0]!=t:continue
                label=key[1:]
                new=original.copy()
                used=np.flatnonzero(ids>=0)
                assert not m['fit'][used].any()
                for i in used:
                    new[i]=interp(get_tree(ids[i]),x[i])
                    assert np.array_equal(new[i,:n],y[i,:n])
                good=(new[:,64:]==y[:,64:]).all(1)
                match=(new[:,:n]==y[:,:n]).all(1)
                hits[n,label].append(good)
                for kind,idx in sets.items():
                    measures.append(dict(seed=w,dose=n,strategy=label,kind=kind,n=len(idx),fit=match[idx].sum(),correct=good[idx].sum(),switched=(ids[idx]>=0).sum(),false_fit=(match[idx]&~good[idx]).sum()))
                for (kind,k,j),idx in cells.items():
                    tforms.append(dict(seed=w,dose=n,strategy=label,kind=kind,k=k,template=j,n=len(idx),correct=good[idx].sum()))
                if label=='self64' and n==64:
                    for changed in (True,False):
                        aa=[i for i in used if rows[i][1]=='split' and bool(good[i])==changed]
                        if aa:
                            i=int(aa[0])
                            examples.append(dict(correct=changed,row=i,seed=w,info=rows[i],old=base[i],program=get_tree(ids[i]),code=ids[i],first_wrong=int(np.where(new[i,64:]!=y[i,64:])[0][0])if not changed else -1))
        models.append(w);safety()
    pairs=[];byseed=[];rng=np.random.default_rng(6022185)
    for n in [16,64]:
        contrasts=[(f'self{v}',k)for v in SHOTS for k in (f'random{v}','none','unlimited')]+[('unlimited','none')]
        for a,b in contrasts:
            x1,x2=np.stack(hits[n,a]),np.stack(hits[n,b])
            for kind,idx in sets.items():
                def blocks():
                    stems=defaultdict(list)
                    for (g,k,j),indices in sorted(cells.items()):
                        if kind==g:
                            stems[k if g=='old'else forms(k)[j][0]].append(indices)
                    return stems
                u=x1[:,idx];v=x2[:,idx]
                diff=(x1.astype(float)-x2).mean(0)
                boot=[];omit=[]
                for part in blocks().values():
                    z=diff[np.array(part)].mean(1)
                    boot.append(rng.choice(z,(5000,len(part))).mean(1))
                    for row in part:
                        omit.append((diff[idx].sum()-diff[row].sum())/(len(idx)-len(row)))
                low,high=np.quantile(np.stack(boot).mean(0),[.025,.975])
                pairs.append(dict(first=a,second=b,kind=kind,dose=n,n=u.size,correct_first=u.sum(),correct_second=v.sum(),gained=(u&~v).sum(),lost=(v&~u).sum(),net=u.mean()-v.mean(),positive=(u.sum(1)>v.sum(1)).sum(),lo=low,hi=high,omit_min=min(omit),omit_max=max(omit)))
                for i,s in enumerate(models):
                    byseed.append(dict(first=a,second=b,kind=kind,dose=n,seed=s,n=len(idx),gained=(u[i]&~v[i]).sum(),lost=(v[i]&~u[i]).sum()))
    stats={k:table('bridge-'+k,p)for k,p in [('lessons',books),('summary',measures),('template',tforms),('time',usage),('paired',pairs),('seed',byseed)]}
    print(put('bridge-results.json',dict(receipt=fh(B/'committed.json'),source=fh('bridge_report.py'),seeds=models,files=stats,examples=examples)))
if __name__=='__main__':
    with job('bridge-scoring'):score()
