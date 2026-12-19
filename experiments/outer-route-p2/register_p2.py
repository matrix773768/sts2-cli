"""One new blind cohort. No older confirmation outcomes used in the data path."""
from common_p2 import *
import subprocess
from od_ids import reserve
import od_identity
def register():
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==HEAD
    assert load(U/'closed.json')==load(D/'results/closed.json')
    assert load(U/'closed.json')['status']=='complete'
    O.mkdir(parents=True,exist_ok=False)
    put(O/'start.json',dict(start=time.time(),job='OR-P2-'+str(time.time_ns()),base=HEAD,free=safe()))
    assert od_identity.verify()==load(U/'identity.json')['deploy']
    assert not (O.parents[1]/'outer-learn-1').exists()
    source=O/'prior.json'
    old=[x for root in (Y,U) for x in load(root/'reservation.json')['reserved']]
    assert len(old)==2088+2064
    put(source,dict(reserved=old))
    reserve(O,'OUTER-ROUTE-P2-independent-v1',dict(confirm=(2020100000,1024)),source)
    ro=load(O/'reservation.json')
    for key in ['seed','low32','master','canon']:
        assert {x[key] for x in old}.isdisjoint(x[key] for x in ro['reserved'])
    build=load(U/'legal/build.json')
    put(O/'legal/build.json',build)
    assert digest(U/'legal/build.json')==digest(O/'legal/build.json')
    oldcfg=load(U/'lock.json')
    for k,h in oldcfg['code'].items():assert digest(D/k)==h
    assert digest(D/'repair_or.py')==load(U/'repair.json')['code']
    for k,h in oldcfg['hashes'].items():assert digest(U/k)==h
    refs=[U/x for x in ['closed.json','lock.json','identity.json','updated.json','anchors.json','tags.json','repair.json',
          'reservation.json','legal/build.json','observer.json']]+[Y/'closed.json',Y/'stop-after-deploy.json',
          O/'legal/build.json',O/'reservation.json',O/'prior.json',A/build['binary']['path'],A/load(U/'observer.json')['path']]
    assert digest(A/build['binary']['path'])==build['binary']['sha256']
    code=[D/k for k in oldcfg['code']]+[D/'repair_or.py',D/'audit_or.py',D/'verify_or.py',
          R/'configs/rep-battle-official.json']+[P/n for n in ('od_run.py','od_live.py','od_build.py','od_ids.py')]+[
          HERE/n for n in ('register_p2.py','common_p2.py','run_p2.py')]
    ids=ro['roles']['confirm']
    cfg=dict(base=HEAD,registered=time.time(),parent=digest(U/'closed.json'),arm='P2',n=1024,seeds=ids,
            version='0.113.0',player='Ironclad',ascension=10,save_load=False,combat='ALL96-26121911',
            outside=['P2 route and ordinary camp in acts 1 and 2','B-XL@32000','REP-5'],params=oldcfg['params'],
            primary='Boss2Clear / 1024 independent new starts, two-sided Wilson 95%',
            protocol='Single arm only. No sample-size changes. Technical errors use same keys. No historical pairs.',
            check='All 1024 independently FULL and read back, compare to the prior P2 interval descriptively. No retuning.',
            activation='Explicit user authorization after confirmation. Cold replay before and after official activation.',
            replay=[0,1,256,511,512,767,1022,1023],block=64,workers=8,prior=ro['prior'],rejected=ro['blocked'],
            code={p.relative_to(R).as_posix():digest(p) for p in code},pins={p.relative_to(A).as_posix():digest(p) for p in refs})
    put(O/'lock.json',cfg)
    put(OUT/'lock.json',cfg)
    csvsave(OUT/'exclude.csv',ro['reserved'])
    print('prelock',len(ids),ro['prior'],digest(O/'lock.json'),safe(),flush=True)
if __name__=='__main__':register()
