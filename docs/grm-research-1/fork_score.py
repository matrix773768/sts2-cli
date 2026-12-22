"""Determine structural, selection, and ambiguity limits after both submissions."""
from fork_setup import *
from integer_check import truth_all,execute
from fork_verify import expression
from exact_run import word
def result():
    cfg=config()
    assert cfg['reference']==fh(Q/'truth.npz')and cfg['order']==fh(Q/'layout.json')
    rows=js(Q/'layout.json');w=get_np(Q/'truth.npz')
    x,y=w['x'],w['y']
    assert len(rows)==576
    truth_all((rows,w['p'],x,y))
    inp=get_np(Q/'issued.npz')
    assert np.array_equal(inp['x'],x[:,:,:64])and np.array_equal(inp['y'],y[:,:64])
    assert js('fork-counted.json')['inputs']==fh(Q/'all.json')
    blocks=[]
    for j,key in js(Q/'all.json')['parts'].items():
        file=Q/('chunk-'+j+'.gz')
        assert int(j)==len(blocks)and fh(file)==key
        blocks+=unpack(file)['proposals']
    methods=js(Q/'models.json');weights=cfg['weights']
    assert len(blocks)==len(x)and methods['source']==fh('fork-lock.json')
    g=defaultdict(list)
    for i,(_,kind,k,u)in enumerate(rows):g[kind,k].append(i)
    examples=[];records=[];lines=[];count=0;experts=0
    for n in [16,64]:
        z={};feasible={};ties={};probes={}
        for k in ['part','full']:
            name=k+str(n);aa=[];ok=[];many=[]
            for j,item in enumerate(blocks):
                level,q,s=item['result'][name]
                ok.append(level>0);many.append(q)
                if level:
                    a,l,f=expression(s,x[j])
                    assert l==level and not (k=='part'and f)
                    assert np.array_equal(a,word(s,x[j]))and np.array_equal(a[:n],y[j,:n])
                    aa.append(a);experts+=1
                else:
                    assert k=='part' and rows[j][1]=='split'
                    aa.append(np.full(192,-1,np.int64))
            feasible[k]=np.array(ok)
            ties[k]=np.array(many)
            v=np.stack(aa)
            z[k]=(v[:,64:]==y[:,64:]).all(1)
            probes[k]=v
        for h,wt in weights.items():
            tag='model-%s-%d'%(h,n)
            p=Q/(tag+'.json')
            assert methods['parts'][tag]==fh(p)
            r=js(p)
            assert r['weights']==wt and r['digest']==fh(p.with_suffix('.npz'))
            data=get_np(p.with_suffix('.npz'));values,_=execute(data['path'],x,True)
            fit=(values[:,:n]==y[:,:n]).all(1)
            assert np.array_equal(fit,data['fit'])and not (fit&~feasible['part']).any()
            z[h]=(values[:,64:]==y[:,64:]).all(1)
            feasible[h]=fit
            records.append(dict(seed=h,n=n,seconds=r['elapsed'],slots=r['slots'],cases=len(values)))
            count+=len(values)
        for (label,f),idx in sorted(g.items()):
            assert len(idx)==12
            for k in z:
                select=z[k][idx];good=feasible[k][idx];possible=feasible['part'][idx]
                lines.append(dict(genre=label,form=f,op=forms(6)[f][0],dose=n,rule=k,n=len(idx),
                      fit=good.sum(),correct=select.sum(),fits_but_wrong=(good&~select).sum(),
                      more_than_one=(ties[k][idx]>1).sum()if k in ties else '',
                      no_part_fit=(~possible).sum(),missed_fit=(possible&~good).sum(),
                      switched_to_part=(z['part'][idx]&~select).sum(),lost_to_part=(~z['part'][idx]&select).sum(),
                      switched_to_full=(z['full'][idx]&~select).sum(),lost_to_full=(~z['full'][idx]&select).sum()))
        for name,ix in [('boundary',~feasible['part']&z['full']),('ambiguous',feasible['part']&~z['part']),('missed',z['part']&~feasible[next(iter(weights))])]:
            if not np.any(ix):continue
            j=int(np.where(ix)[0][0]);term=blocks[j]['result']
            examples.append(dict(kind=name,dose=n,index=j,form=rows[j][2],fields=w['p'][j].tolist(),part=term[f'part{n}'],full=term[f'full{n}'],target=forms(6)[rows[j][2]]))
    agg=[];rng=np.random.default_rng(8913083)
    for key in ['split','peelable']:
        for n in (16,64):
            for solver in ('part','full','trained'):
                rows2=[u for u in lines if u['genre']==key and u['dose']==n and (u['rule']in weights if solver=='trained'else u['rule']==solver)]
                v=5 if solver=='trained'else 1
                assert len(rows2)==24*v
                nums={k:sum(row[k]for row in rows2)for k in ['n','fit','correct','fits_but_wrong','no_part_fit','missed_fit','switched_to_part','lost_to_part','switched_to_full','lost_to_full']}
                base=dict(genre=key,shots=n,solver=solver,**nums)
                for metric in ('no_part_fit','correct'):
                    values=np.array([a[metric]for a in rows2]).reshape(24,v).mean(1)/12
                    low,high=np.quantile(rng.choice(values,(5000,24)).mean(1),[.025,.975])
                    base[metric+'_lo']=low;base[metric+'_hi']=high
                agg.append(base)
    print(put('fork-results.json',dict(learned=count,exact=experts,script=fh('fork_score.py'),receipts=fh(Q/'models.json'),witness=examples,summary=table('fork-summary',agg),rows=table('fork-rows',lines),cost=table('fork-learned',records))))
if __name__=='__main__':
    with job('fork-score'):result()
