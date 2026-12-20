"""Engineering checks on disjoint seeds. Never dispatch a production job here."""
import prepare as p
from prepare import *
def fixture():
    data=load(W/'pilot-frame.gz')
    bs=data['B']
    b=[dict(bs['order'][k][0],keys=keys('test')[j:j+1]) for j,k in enumerate(bs['pop'])]
    g=[dict(data['G']['seq'][k][0],id=k,keys=[keys('test')[4+2*j:6+2*j]]) for j,k in enumerate(STAGES)]
    return b,g
def smoke(mode):
    boot()
    bs,gs=fixture()
    for b in bs:
        t=boss_task(b)
        print('bound',b['world'],b['boss'],flush=True)
        for k,task in t['tasks'].items():
            q=condition(task['q'],b['keys'][0])
            z=preview(q)
            validate(task,q,z)
            if k=='N_L':
                assert z==preview(q)
                assert z['opening']!=preview(condition(q,keys('test')[20]))['opening']
            print(k,z['entry']['hp'],z['entry']['potions'],flush=True)
    gs=[first(r) for r in gs]
    ds=assign_donors(gs,1,True)
    for r in gs:
        z=growth_task(dict(r,**ds[r['id']]))
        pair=z['pairs'][0]
        print('draft',r['stage'],r['A'],r['B'],len(pair['A']['moves']),pair['edit'],flush=True)
    q=pair['A']['q']
    import copy
    probe=copy.deepcopy(q)
    probe['rp6']['items'][-1]['pick']=7
    preview(condition(probe,keys('test')[15]),True)
    bad=copy.deepcopy(q)
    bad['rp6']['items'][-1]['gap'].pop()
    preview(condition(bad,keys('test')[16]),True)
    probe=copy.deepcopy(pair['A'])
    probe['draft']='altered'
    try:validate(probe,q,preview(condition(q,keys('test')[17])))
    except AssertionError:pass
    else:raise AssertionError('hook mismatch')
    assert conflict(dict(native_counters=[['PetrifiedToad',1,False]]))
    one=copy.deepcopy(r);one['hidden']=['later','different']
    assert first(one)['first_hash']==r['first_hash']
    print('tests pass',stamp())
if __name__=='__main__':supervise(smoke)
