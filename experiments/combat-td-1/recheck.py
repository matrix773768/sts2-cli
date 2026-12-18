"""Reproduce the development trial and reader totals. No game runs and no writes."""
from night import *
import rp_review as review
from rp_verify import coverage,independently_count,Dataset
from rp_audit import audit
from targets import tests
from resume import recover

def paired():
    allocation=obj(X/'paired/allocation.json.gz')
    rows,witness,counts=review.entry(allocation)
    panels,checked=review.conditions(allocation)
    result=read(RES/'pair-verification.json')
    assert checked==result['checks'] and counts==result['counts']
    assert packed(witness)==packed(obj(RES/'shared-prefix.json.gz'))
    intervals=review.evaluate('entry',rows)
    for k,z in panels.items():review.evaluate(k,z)
    for x,y in zip(intervals,review.csvrows('balanced-pilot.csv'),strict=True):
        for k,value in x.items():
            if isinstance(value,str):assert value==y[k]
            else:assert np.isclose(value,float(y[k]),atol=1e-10,rtol=0)
    print('paired',len(rows),len(panels['C']),intervals[7],flush=True)

def main():
    assert sys.argv[1:] in ([],['--parents'],['--pairs-only'])
    tests();recover();paired()
    if sys.argv[1:]==['--pairs-only']:return
    release=Dataset(verify=True)
    final=read(RES/'verified.json')
    assert pin(release.path)==final['catalog'] and coverage(release)==final['counts']
    assert independently_count(release)==final['cells']
    if sys.argv[1:]==['--parents']:
        for i,p in enumerate(sorted((X/'validation').glob('*/*.json'))):
            note=read(p);c=Counter()
            for part in note['parts']:c.update(audit(part))
            assert c==note['counts']
            if i%20==0:print(i,p.parent.name,flush=True)
    print('verified',len(release.fights),len(release.points),final['cells'])
if __name__=='__main__':main()
