"""Evidence for the failed T rollout. Separate pre/post-reveal receipts; no replacement of original."""
from scope_read import *
def check_scenario():
    start()
    p=list((OUT/'hosts').glob('*/faults/c-*-3626009947-*.json'))
    cases=[read(v)for v in p if read(v)['step']==25];assert cases
    d=cases[0];u=d['wanted'];v=d['reached'];q=d['tape']
    assert all(a['tape']==q and a['wanted']==u and a['reached']==v for a in cases)
    assert [k for k in u if u[k]!=v[k]]==['discard']
    assert u['discard'][:-2]==v['discard'][:-2] and u['discard'][-2:]==v['discard'][-2:][::-1]
    g=data('recheck/deep.gz')['cases'][16]
    k=ticket('deep',g,1)
    assert data(f"fail/deep/{g['name']}-1.gz")['ticket']==k
    enc=[];xsets=collections.defaultdict(set)
    with closing(port.Paired())as pr:
        z=port.frames(g['r'],k,q,pr)
        assert z[-1]['board']==d['actual']and z[-2]['board']==d['before']
        for i in range(512):
            front=port.frames(g['r'],k,q[:20],pr)
            y=pr(ticket=100+i,actions=q[20:24],init=True)
            assert front[-1]['board']==y[0]['board']
            for ix,r in enumerate(y):
                xsets[ix].add(hashlib.sha256(orjson.dumps([r['board'],r['detail']],option=orjson.OPT_SORT_KEYS)).hexdigest())
            b=y[3]['board']
            assert [w['kind']for w in b['top']]==['FightMe']
            assert b['bag'][0][0]['kind']=='Soul'and len(b['bag'])==1
            hand=[w['kind']for w in y[-1]['board']['hand']]
            assert hand[0]=='Dismantle'and set(hand[1:])=={'Soul','FightMe'}
            enc.append(dict(trial=i,declared=b['top'][0]['kind'],first=hand[1],second=hand[2]))
        print(len(cases),{k:len(v)for k,v in xsets.items()},[collections.Counter(x['first']for x in enc[:l])for l in (32,512)])
        assert all(len(xsets[j])==1 for j in range(4)) and len(xsets[4])==2
    save(DOC/'INSERTION.csv',enc)
def examine(tag='gcut'):
    start()
    pre=data('recheck/deep.gz');g=pre['cases'][16]
    j,k=16,1;env=ticket('deep',g,k)
    group='diagnostic/deep';key=f"{group}/{g['name']}-{k}.gz"
    failed=data(f"fail/deep/{g['name']}-{k}.gz")
    with closing(port.Host(tag,math=False))as h,closing(port.Paired())as pr:
        h.paired=pr
        root=port.base(g['r'],h.probe)
        u=[None]*len(g['paths']);hits=[]
        for a in failed['order']:
            w=g['paths'][a]
            opt=dict(at=g['at'],ticket=env)
            if a:opt.update(rule=dict(mode='reprice',at=g['at'],anchor=g['paths'][0],word=w))
            v=port.run(h,root,g['r'],opt,False)['result']
            assert strip(point(v,g['at']))==g['prior']
            assert v['tape'][:len(w)+g['at']]==g['prefix']+w
            for off,t,_,_,r in v['log']:
                e=r.get('resource',{})
                if e.get('status')=='revealed':
                    assert v['tape'][off:off+len(e['committed'])]==e['committed']
                    hits.append(dict(position=a,turn=t,offset=off,word=e['full'],used=e['committed'],value=v['settled']))
            old=failed['runs'][a]
            if old:assert old['tape']==v['tape']and old['settled']==v['settled']
            u[a]=v
        assert len({v['public']for v in u})==1
    put(key,dict(j=j,col=k,ticket=env,order=failed['order'],runs=u,tag=tag,exe=binary(tag),hits=hits))
    print(hits,[v['settled']for v in u])
    assert any(r['position']==7 and r['offset']==20 and len(r['used'])==4 for r in hits)
if __name__=='__main__':
    if 'column'in sys.argv:examine()
    else:check_scenario()
