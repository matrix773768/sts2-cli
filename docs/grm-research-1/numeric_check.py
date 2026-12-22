"""Post-hoc reporting for the original personal development panels. No main exam access."""
from integer_check import *
from family_check import strict
def foldup(pred,op):
    z=pred.astype(np.int64).reshape(*op.shape,4)
    hi=z.max(-1);lo=z.min(-1)
    return np.stack((hi,lo,z.sum(-1),hi-lo),2)[np.arange(len(z))[:,None],np.arange(op.shape[1]),op]
def direct():
    from numeric_eval import sample_data
    from agg_run import setting
    book=strict()
    out=[];agg=[];size=0;inp=0
    for tag in ('numeric','inverse-eval','agg-eval'):
        back=tag=='inverse-eval';aggregate=tag=='agg-eval'
        for d in sorted((D/tag).iterdir()):
            m=js(d/'info.json')
            panel=m.get('panel',m.get('name'))
            method=m.get('kind',m.get('method'))
            data=setting(panel)[0] if aggregate else sample_data('screen' if panel=='lite'else panel)[0]
            truth_all(data)
            c,p,x,y=data[:4]
            assert m['x']==sha(x.tobytes())and m['y']==sha(y.tobytes())
            assert list(map(list,c))==m['cases']and m.get('positions',m.get('indices'))==p
            inp+=len(y)
            sets=defaultdict(list)
            for j,(k,t,l,r)in enumerate(c):
                sets[k,t].append(j)
                if k<5 and t=='transfer':
                    sets[k,'alias'if book[k,l][1]else 'novel'].append(j)
            for file in sorted(d.glob('*.npz')):
                note=js(file.with_suffix('.json'));assert note['sha']==fh(file)
                z=get_np(file)
                w,n=map(int,file.stem.split('-')[-2:])
                v,keys=execute(z['actions'if back or aggregate else'action'],x,back)
                size+=len(v);off=256 if aggregate else 64
                if aggregate:
                    mode=file.stem.split('-')[0]
                    op=data[4][:,:n].copy()
                    if mode!='mix':op[:]=['max','min','sum','range','duplicate'].index(mode)%4
                    def train(q):return q[:,:n].repeat(4,-1)if mode=='duplicate'else q[:,:4*n]
                    fit=(foldup(train(v),op)==foldup(train(y),op)).all(1)
                    assert np.array_equal(fit,z['hit']>0)
                    ask=np.tile(np.repeat(np.arange(4),8),(len(v),1))
                    ok=foldup(v[:,256:],ask)==foldup(y[:,256:],ask)
                    eq(z,post=ok.sum(1),aggregate_ok=ok.all(1),novel_op=ok[:,-8:].all(1))
                else:
                    mode='row'
                    fit=(v[:,:n]==y[:,:n]).all(1)
                    assert np.array_equal(fit,z['support']if back else z['support_depth']>0)
                scored=v[:,off:]==y[:,off:]
                hit=scored.all(1)
                eq(z,query_ok=hit,num=scored.sum(1),mae=np.abs(v[:,off:]-y[:,off:]).mean(1))
                for (k,t),u in sets.items():
                    q=dict(design=panel,method=method,seed=m['seed'],step=m['step'],mode=mode,width=w,n=n,k=k,split=t,rows=len(u),fit=fit[u].sum(),hit=hit[u].sum(),correct=scored[u].sum(),mae=z['mae'][u].mean())
                    if aggregate:
                        if t!='novel':
                            r=next(l for l in note['values']if l['size']==k and l['split']==t)
                            assert (r['exact'],r['n'],r['fit'])==(q['hit'],q['rows'],q['fit'])
                        agg.append(dict(**q,other=ok[u].all(1).sum(),range_last=ok[u,-8:].all(1).sum()))
                    else:out.append(q)
            safety()
    table('number-initial',out);table('aggregate-initial',agg)
    return dict(predictions=size,instances_with_repeats=inp)
def active():
    import peel_active as b
    import experiment_design as f
    out=[];predictions=0
    for back in (False,True):
        for d in sorted((D/('active-interval'if back else 'acquire')).iterdir()):
            if d.name.startswith('testonly'):continue
            m=js(d/('data.json' if back else 'info.json'))
            kind=m['method' if back else 'identity']
            data=b.dataset(m['rseed'],m['per'],m['wide']) if back else f.experimental_data(m['seed'],m['per'],m['num'],m['scale'])
            truth_all(data)
            c,p,x,y=data
            assert sha(x.tobytes())==m['x' if back else 'features']
            assert sha(y.tobytes())==m['y' if back else 'answers']
            report=js(d/'done.json')
            seen=None
            for i,n in enumerate([4,8,16,32,64]):
                file=d/f'{n}.npz'
                z=get_np(file)
                assert fh(file)==(report['times'][i]['digest'] if back else report['proof'][str(n)])
                ids=z['support'if back else'index']
                assert ids.min()>=0 and ids.max()<192 and (np.diff(np.sort(ids,1),axis=1)>0).all()
                if seen is not None:assert np.array_equal(ids[:,:seen.shape[1]],seen)
                seen=ids
                assert np.array_equal(np.take_along_axis(y,ids,1),z['observed'if back else'seen'])
                for key in (('action','warm') if back else ('action',)):
                    pred,_=execute(z[key],x,back)
                    fit=np.take_along_axis(pred==y,ids,1).all(1)
                    queries=pred[:,192:]==y[:,192:]
                    passed=queries.all(1)
                    if back:
                        assert np.array_equal(passed,report['metrics'][str(n)]['self_ok' if key=='action'else'memory'])
                    else:eq(z,correct=passed,num=queries.sum(1))
                    predictions+=len(passed)
                    for k in range(2,7):
                        u=[j for j,t in enumerate(c)if t[0]==k or k==2]
                        out.append(dict(kind=kind,mode=m['mode'],key=key,n=n,k=k if k>=3 else 'any',total=len(u),fit=fit[u].sum(),hit=passed[u].sum(),normal=queries[u,:64].all(1).sum(),other=queries[u,64:].all(1).sum(),edge=(ids[u]>=96).sum()))
            safety()
    table('number-active',out)
    return predictions
if __name__=='__main__':
    with job('verify-early-numbers'):
        r=dict(active=active(),sweep=direct(),verifier=fh('integer_check.py'),source=fh('numeric_check.py'))
        print(put('number-verified.json',r),r)
