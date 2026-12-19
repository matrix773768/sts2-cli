from base_or import *
from od_ids import reserve
import od_identity
import csv
def main():
    guard()
    for line in (D/'SHA256SUMS').read_text().splitlines():
        h,name=line.split('  ')
        assert digest(D/name)==h
    assert not (U.parents[1]/'outer-learn-1').exists()
    assert T['head']=='abe8e840f625dbdbbe9de0662bbfcb544145e2d1'
    assert od_identity.verify()==load(Y/'identity.json')
    p=Y/'reservation.json'
    with (P/'results/exclude.csv').open() as f:
        prior=list(csv.DictReader(f))
    assert len(prior)==2088 and {int(x['seed']) for x in prior}=={v['seed'] for v in load(p)['reserved']}
    reserve(U,'OR1-v1',dict(parity=(2019100000,4),pilot=(2019110000,12),confirm=(2019200000,2048)),p)
    v=load(U/'reservation.json')
    for k in ('seed','canon','master','low32'):
        assert not {x[k] for x in prior}.intersection(str(x[k]) for x in v['reserved'])
    late=U.parents[1]/'outer-rl-1/20261212-0733/models/matched-camp.json'
    camp=load(late)
    assert camp['scope']==['rest'] and camp['upgrade_at']=={'1':.76,'2':.75} and camp['margin']['rest']==.04
    with (D.with_name('storage-2')/'results/experiments.csv').open(encoding='utf8') as f:
        storage={r['unit']:int(r['removed_files']) for r in csv.DictReader(f) if r['unit'].split('/')[-1] in
            ('combat-data-1','outer-explore-0','outer-rl-1','outer-replay-9')}
    assert len(storage)==4 and not any(storage.values())
    put(U/'identity.json',dict(deploy=load(Y/'identity.json'),camp=digest(late),roster=digest(U/'reservation.json'),
            storage=storage,prior=digest(p),stop=digest(Y/'stop-after-deploy.json'),learn_reservation=None))
    print('identity OK',elapsed(),flush=True)
if __name__=='__main__':main()
