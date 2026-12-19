"""One forward-only precommit. Does not access any confirmation artifact."""
from exercise_or import exercise,PARAM
from base_or import *
import math
def main():
    with lock():
        guard()
        assert not (U/'confirm').exists()
        passed=exercise()
        speed=load(U/'measure.json')
        assert len(speed['rows'])==108 and len(load(U/'checked.json')['rows'])==4
        q=min(36/x[1] for x in speed['stamps'][1:])
        checkfiles=['identity.json','reservation.json','history.json','observations.gz','anchors.json','tags.json',
                    'build.json','legal/build.json','observer.json','initial.json','updated.json','pilot.json',
                    'measure.json','parity.json','control.json','checked.json','engineering.gz']
        hashes={f:digest(U/f) for f in checkfiles}
        for f in ('legal/build.json','build.json'):
            item=load(U/f)['binary']
            assert digest(A/item['path'])==item['sha256']
        assert digest(Y/'stop-after-deploy.json')==load(U/'identity.json')['stop']
        files={x.name:digest(x) for x in D.iterdir() if x.suffix in ('.py','.rs','.md') and x.is_file()}
        assert digest(Y/'closed.json')==T['prior']
        # Reserve a cold reverse block and one conservative two-block dispatcher tail in addition to closing.
        extra=math.ceil(max(135,1.7*72/q)+speed['stamps'][0][1]+30)
        budget=int(remaining()-900-extra)
        cap=math.floor(.70*q*budget/9)
        assert cap>0
        tiers=[32,64,128,256,384,512,768,1024,1536,2048]
        n=max([v for v in tiers if v<=cap],default=cap)
        src=load(U/'reservation.json')['roles']['confirm'][:n]
        cfg=dict(arms=ARMS,primary=['P2','C'],pairs=PAIRS,assigned=n,seeds=src,
                 reverse=sorted(set([0,n//2,n-1])),workers=8,block=8,params=PARAM,checks=passed,
                 code=files,hashes=hashes,table=hashes['updated.json'],start=T,elapsed=elapsed(),
                 q=q,additional_reserve=extra,closing=900,usable=budget,safe=.70*q,cap=cap,tiers=tiers,
                 order='left rotate i mod 9 then reverse each odd group of 9, reverse audit flips',
                 process='world FULL incl both acts, common Legacy except route/rest, native ID',
                 ranges='other than P2-C all exploratory, 20k paired world bootstrap, unknown envelopes',
                 engineering='pilot = frequency proxy, measure = public bag, same 12, one refresh only',
                 exclusions='all reserved 2064 incl 4 parity, 12 engineering and 2048 confirmation candidates')
        put(U/'lock.json',cfg)
        print('locked',n,cap,q,budget,elapsed(),digest(U/'lock.json'),flush=True)
if __name__=='__main__':main()
