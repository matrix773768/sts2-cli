"""Independent readback of endpoints, legality, tie choices, utility and root-paired uncertainty."""
from lab import *
ROOT=D/'turn'
def compute():
    base=ROOT/'locked';labels=ROOT/'locked-native'
    contract=js('turn-lock.json')
    assert fh(base/'lock.json')==contract['lock']
    assert fh(base/'public.gz')==contract['public']
    for pp,ref in [(X,contract['files']),(ROOT,contract['support'])]:
        assert all(fh(pp/k)==v for k,v in ref.items())
    tasks=unpack(base/'public.gz')
    cmds=unpack(labels/'commands.gz')
    assert cmds==[row for t in tasks for row in t['commands']]
    proof=unpack(base/'proof.gz')
    truth=[]
    nodes=0
    for j in range(0,len(cmds),48):
        f0=labels/f'raw{j}-0.gz';f1=labels/f'raw{j}-1.gz'
        assert min(f0.stat().st_mtime_ns,f1.stat().st_mtime_ns)>=Path('turn-lock.json').stat().st_mtime_ns
        assert fh(f0)==fh(f1)
        rows=unpack(f0)
        for i,seq in enumerate(rows):
            v=(j+i)//4;w=(j+i)%4
            token=tasks[v];start=cmds[j+i]
            forest={}
            for r in seq:
                key=str(r[0]).lstrip('0')
                assert key not in forest
                states=[r[k]for k in (3,4,5,2,6,7,8,9)]
                damage=start[5]-states[1]
                deficit=0 if r[4]==0 else max(0,token['threshold']-r[2])
                forest[key]=[damage-deficit-deficit,states]
            for r in seq:
                key=str(r[0]).lstrip('0')
                legal={key+str(a+1)for a in range(4)if r[18]&(1<<a)}
                assert legal=={w for w in forest if len(w)==len(key)+1 and w[:-1]==key}
            assert forest==proof[v][w]
            nodes+=len(forest);truth.append(forest)
    assert len(truth)==4*len(tasks)
    summaries=[];results={}
    logs=unpack(base/'evaluated.gz')
    for name,h in contract['arms'].items():
        f=base/(name+'.gz')
        assert fh(f)==h
        forecasts=unpack(f)
        rt=[z for z in logs if z['arm']==name]
        assert len(rt)==len(tasks)==len(forecasts)
        for i,(r,t,z)in enumerate(zip(rt,tasks,forecasts)):
            assert (r['group'],r['rep'])==(t['group'],t['rep'])
            (_,_,_),allpred=z
            best=[];ids=[]
            for a in allpred:
                v=max(q[0]for q in a.values())
                best.append(v)
                ids.append(sorted([k for k,u in a.items()if u[0]==v],key=lambda k:(len(k),k))[0])
            choice=best.index(max(best));planned=ids[choice]
            assert choice==r['card']and planned==r['plan'][1:]
            native=truth[4*i:4*i+4];values=[max(z[0]for z in a.values())for a in native]
            path=planned
            while path not in native[choice]:path=path[:-1]
            u,s=native[choice][path]
            ok=path==planned or s[1]==0
            assert r['invalid']==int(not ok)
            assert max(values)-u==r['regret'] and int(u==max(values)and ok)==r['optimal']
            assert int(values==best)==r['all_values']
            assert values[choice]==max(values)-r['card_gap']
            assert r['tree_ok']==int(allpred==native)
        results[name]=rt
        def total(k):return sum(r[k] for r in rt)
        summaries.append(dict(arm=name,n=len(rt),trees=total('tree_ok'),values=total('all_values'),optimal_card=total('card_opt'),actual=total('optimal'),regret=total('regret'),choice_gap=total('card_gap'),action_gap=total('plan_gap'),bad=total('invalid'),killed_early=total('stopped_by_kill'),improved=total('positives')if 'positives'in rt[0]else sum(r['best_gain']>0 for r in rt),threshold_flip_error=sum(r['sign']==0 for r in rt),gain_mae=total('delta_error')/len(rt)))
    table('turn-verified',summaries)
    a,b=contract['compare']
    rng=np.random.default_rng(871315)
    j=len(tasks);per=contract['per']
    order=rng.integers(per,size=(5000,j))+np.arange(j)//per*per
    assert all(t['rep']==i%per for i,t in enumerate(tasks))
    paired=[]
    for key in ('optimal','card_opt','regret','all_values','tree_ok'):
        u=np.array([r[key]for r in results[a]])
        v=np.array([r[key]for r in results[b]])
        delta=u-v
        l,h=np.percentile(delta[order].mean(1),[2.5,97.5])
        paired.append(dict(key=key,n=len(delta),active=int(u.sum()),isolated=int(v.sum()),plus=int((delta>0).sum()),minus=int((delta<0).sum()),average=delta.mean(),lo=l,hi=h))
    table('turn-paired',paired)
    result=dict(methods=len(summaries),roots=j,forests=len(truth),nodes=nodes,raw_streams=len(list(labels.glob('raw*.gz'))),proof=fh(base/'proof.gz'),labels=fh(base/'evaluated.gz'),source=fh('turn-lock.json'))
    put('turn-verified.json',result)
    print(result)
    for v in summaries:print(v['arm'],v['trees'],v['values'],v['optimal_card'],v['actual'],v['regret'],v['bad'])
    print(paired[0])
if __name__=='__main__':
    with job('turn-independent'):compute()
