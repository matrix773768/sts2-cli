"""Pure tests of cross-fitting, HP units, exact tie credit and whole-world inference."""
from domain9 import *
from rp_plan9 import DES,put5
from history9 import *
from metrics9 import statistics9
from rp_lock9 import joint_decisions,normalize

def synthetic():
    obs={g:[] for g in NAMES+H_NAMES}
    fake={}
    tasks=[]
    nodes=[(101,1),(101,2),(102,1)]
    for w,act in nodes:
        name=f'{w}-{act}-one'
        fake[name]=dict(act=act,seed=w,region='test',menus=[dict(history=2,offers=[['foo',False]]*3)],
             start=dict(deck=[],floor=1))
        for enemy in ('X_ELITE','Y_BOSS'):
            t=dict(id=name,seed=w,enemy=enemy,moves=[[i] for i in range(4)],n=8)
            for g in obs:
                gap=act if w==101 else -1
                values=[10,10+gap,20,35]
                if g=='replica':values=[10,10-gap,20,35]
                obs[g].append(dict(t=t,rows=[dict(a=i,k=k,net=v,won=1) for i,v in enumerate(values) for k in range(8)]))
            pred={a:[0.,1.,2.,3.] for a in MODELS}
            pred['V7']=[1.,0.,2.,3.]
            pred['resource']=[3.,3.,3.,3.]
            tasks.append(dict(id=name,enemy=enemy,moves=t['moves'],p=pred,choice={a:decide(v) for a,v in pred.items()}))
    lock=dict(predictions=[dict(seed=i,rows=tasks,joint=joint_decisions(tasks)) for i in (333,444)])
    stat=statistics9(obs,lock,fake,set())
    row=next(r for r in stat['paired'] if (r['arm'],r['control'])==MAIN and
        r['scope']=='all' and r['run']=='mean' and r['panel']=='primary')
    assert row['delta']==.25 and row['worlds']==2 and row['plus']==row['minus']==1
    merged=joint_tables(obs,lock,fake)
    result=next(r for r in merged['joint_summary'] if r['panel']=='primary' and
        r['arm']=='N8' and r['metric']=='A_gain')
    # N2 selects arm 1 in the first world and arm 0 in the second.
    assert result['delta']==9.25
    assert normalize([4]*4)==[0.]*4
    assert picks(merge([1,2,3,4],[4,3,2,1],True))==(0,1,2,3)
    assert award((0,1),[1,7])==4
    return dict(world_delta=row['delta'],opposite_fold_gain=result['delta'],tie=True)

if __name__=='__main__':
    gate(200000000)
    configure('cpu')
    v=synthetic()
    old=regression8()
    print('synthetic',v,flush=True)
    for r in old:
        if r['arm']=='H8' and r['metric']=='B_gain':
            print('RP8',r['panel'],r['menus'],r['delta'],r['lo'],r['hi'],flush=True)
    print(put5(DES/'synthetic.json.gz',dict(unit=v,rp8=old)))
