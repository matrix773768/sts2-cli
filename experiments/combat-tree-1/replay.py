"""Separate readers over every frozen trajectory. Policy is neither given the
external observation stream nor told which sample is being re-read."""
from main_tree import *
def read_one(k):
    checks=Counter()
    with service(Z3/'reader') as rd:
        for r in roster()[k::6]:
            seen={};hashes=[];local=Counter()
            for j in range(8):
                v=group(r,j)
                heads=set()
                salt=number('complete-outer',r['key'],j)
                for arm,b in v.items():
                    a=b['steps']
                    assert b['salt']==salt and b['wall']>=b['ns']>0
                    assert sum(q[5] for q in a)==b['paid']
                    obj=send(rd,'check',r,'G' if arm=='G1' else 'record',24,salt,len(a),*(q[2] for q in a))
                    assert obj['B']==[[b['paid'],b['won'],b['last']]]
                    assert len(obj['D'])==len(a)
                    heads.add(tuple(a[0][:2]))
                    for q,z in zip(a,obj['D']):
                        assert q[:8]==z[:8]
                        if arm not in SAMPLED+['G1','E2']:assert q[22]==0
                        if arm in ('E2','G1'):
                            v0=q[:17]
                        else:v0=q[:10]
                        key=arm,q[0]
                        if key in seen:
                            local['same']+=1
                            assert seen[key]==v0
                        else:seen[key]=v0
                        local['moves']+=q[4];local['fragments']+=1
                    local['runs']+=1;local['unfinished']+=1-b['won']
                    assert a[0][:8]==v[arm]['steps'][0][:8]
                    if j==0:
                        q=get('eval/'+r['rank']+'-'+arm+'.gz')
                        assert q['D'][0][:8]==a[0][:8]
                    else:
                        assert a[0][:8]==first[arm]['steps'][0][:8]
                assert len(heads)==1
                if not j:first=v
                hashes.append(pin(OUT/('many' if j else 'solo')/(r['rank']+'-'+str(j)+'.gz')))
            checks.update(local)
            save('review/'+r['rank']+'.json',dict(counts=local,files=hashes))
    return checks
def math():
    cfg=checkplan()
    with ThreadPoolExecutor(6) as run:stats=sum(run.map(read_one,range(6)),Counter())
    assert stats['runs']==8*len(PANEL)*28
    save('review/math.json',stats)
    print('math',stats)
def admit():
    cfg=checkplan()
    t=base()
    view=t.access.load_dev()
    ids={v['rank']:v for v in roster()}
    from source import blocked
    verified=[]
    for r,g,_ in t.verify_all(set(ids)):
        t.access.require_dev(view,r['entry'],r['donor'])
        z=ids[r['rank']]
        assert t.key(r)==z['key'] and t.donor(r)==z['donor'] and not blocked(r)
        assert list(g.code)==z['code'] and list(g.init)==z['state'] and g.x[121]==g.init[124]==0
        verified.append(r['rank'])
    assert set(verified)==set(ids) and len(verified)==28
    save('review/admit.json',verified)
    print('admitted',len(verified))
if __name__=='__main__':
    for key in sys.argv[1:]:globals()[key]()
