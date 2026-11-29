"""Test the deployed reader with analytic episodes and the original audit's frozen data."""
import csv
import gzip
import json
import struct
from pathlib import Path
import tempfile
import numpy as np
from credit import COMBAT,phase_id,read

HERE=Path(__file__).resolve().parent
WORLD=HERE.parents[2]

def expected(reward,values,indices):
    # Independent sum of discounted TD residuals on non-overlapping intervals.
    ends=indices[1:]+[len(values)]
    deltas=[sum(reward[i:j])+(values[j] if j<len(values) else 0)-values[i] for i,j in zip(indices,ends)]
    return [sum(.97**k*d for k,d in enumerate(deltas[t:])) for t in range(len(indices))]

def main():
    audit=WORLD/'fw1-gae-audit'
    with tempfile.TemporaryDirectory(dir=WORLD/'fw2-work') as tmp:
        p=Path(tmp)/'episodes.bin'
        phases=[phase_id('MapChoice'),COMBAT,COMBAT,phase_id('RestSite'),COMBAT]
        rewards=[.002,.05,.002,0.,1.]
        values=[.1,.3,.2,.15,.4]
        body=b''.join(struct.pack('<3H3fHHfH',1,1,0,0.,v,r,key,1,0.,2) for key,r,v in zip(phases,rewards,values))
        p.write_bytes(b''.join(struct.pack('<IB',5,c)+body for c in (0,0,1)))
        eps=[('A',5),('B',5),('C',5)]
        b=read(p,1.,eps);a=read(p,1.,eps,'atomic')
        target=expected(rewards,values,[0,3])
        for j in (0,5):
            np.testing.assert_allclose([b[j][8],b[j+3][8]],target,atol=1e-7)
            assert b[j+3][6]+b[j+3][8]==1.
            for i in (1,2,4):assert a[j+i][8]==b[j+i][8]
        assert [d[8] for d in b[10:]]==[d[8] for d in a[10:]]
    results={}
    for name in ('early','later','sampled-win'):
        with gzip.open(audit/name/'replayed-episodes.json.gz') as f:episodes=json.load(f)
        eps=[(r['task'],len(r['actions'])) for r in episodes if r['status'] in ('Victory','BattleVictory','Death')]
        batch=read(audit/name/'replayed.bin',1.,eps)
        with gzip.open(audit/name/'steps.csv.gz','rt') as f:ref=list(csv.DictReader(f))
        err=max(abs(d[8]-float(q['D'])) for d,q in zip(batch,ref))
        v_err=max(abs(d[6]+d[8]-float(q['D_target'])) for d,q in zip(batch,ref))
        assert len(batch)==len(ref) and max(err,v_err)<1e-9
        results[name]=dict(steps=len(batch),advantage_max_error=err,target_max_error=v_err)
    (HERE/'checks.json').write_text(json.dumps(results,indent=1))
    print(results)

if __name__=='__main__':main()
