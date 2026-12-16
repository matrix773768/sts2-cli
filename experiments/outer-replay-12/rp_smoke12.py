"""Exercise both serialized cold model paths and the exact choice/statistics functions on pilots."""
from domain12 import *
import rp_predict12 as prediction
from rp_predict12 import *
from rp_select12 import unit,allocate_tiers,selections,exact_quarter,candidates
import rp_learn12 as fitmod
from rp_transfer12 import *
import stats12
def test():
    configure('cpu')
    stats12.tests()
    from rp_select12 import world_round
    normal=list(world_round([unit(u) for u in candidates('pilot2')],'N'))
    other=[]
    for group in ['pilot-breed','restore']:
        for u in candidates(group):
            x=unit(u)
            x.update(tag=x['tag'].replace('test','').replace('pilot-','main-'))
            other.append(x)
    a,b,report=selections(normal,other,400)
    combo=list({x['id']:x for x in a+b}.values())
    allocate_tiers(combo)
    assert len(exact_quarter(b))==100
    print('quota',report,flush=True)
    trial=[]
    for x in normal[:12]:
        u=find(x['id'])
        trial.append(dict(x,enemies=enemies(u,'trial')))
    prediction.models=lambda transfer:((V7,load(s)) for s in RUNS)
    z=dict(held=trial)
    assert prediction.compute(z,False)==prediction.compute(z,False,True)
    r=JOB/'engineering'/str(time.time_ns())
    fitmod.MODEL=r
    fitmod.DATASET=r/'test.json'
    put5(fitmod.DATASET,dict(test=True))
    from rp_test12 import tiny
    items,ys,_=tiny('PO')
    data=make_set(items[:128],ys[:32],'cpu')
    result=fitmod.fit(CARD,RUNS[0],8,data,data,'cpu')
    assert fitmod.fit(CARD,RUNS[0],8,data,data,'cpu')==result
    print('cold, replacement and locks ok',result,flush=True)
if __name__=='__main__':test()
