"""Post hoc value ranking on the common, already confirmed menu outcomes."""
from domain6 import *
from rp_export6 import dump,DES,record,problem,signals,codes
from public6 import Value,state_at
from statistics import fmean
from itertools import combinations
import numpy as np

def main():
    fixed=read(JOB/'models/frozen.json.gz')
    values={'V0':Value(read(JOB/'models/warm.json.gz')['model']),
        'V':Value(fixed['V']),'resource':Value(fixed['resource'])}
    scores=[]
    for entry in read(DES/'submitted.json.gz')['entries']:
        s=entry['seed']
        assert s not in set(fixed['V']['worlds'])
        # Only the locked family. Exclude exact duplicate actions and average
        # across tied scores rather than breaking a score tie using a label.
        seq=sorted({tuple(v) for v in entry['picks'].values()})
        features=[state_at(problem(s),v) for v in seq]
        predictions={k:f(features) for k,f in values.items()}
        p=[signals(record(s,codes(q),'confirm')['labels'])['p'] for q in seq]
        for k,x in predictions.items():
            strict=[(i,j) for i,j in combinations(range(len(p)),2) if p[i]!=p[j]]
            rank=[.5+.5*float(np.sign((p[i]-p[j])*(x[i]-x[j]))) for i,j in strict]
            best=[i for i,y in enumerate(x) if y==max(x)]
            regret=max(p)-fmean(p[i] for i in best)
            scores.append(dict(seed=s,model=k,actions=len(seq),sequences=seq,
                predictions=x.tolist(),measured=p,first=best,regret=regret,
                average_p=fmean(p),control_p=p[seq.index(tuple(entry['picks']['rule']))],
                strict=len(strict),concordance=fmean(rank) if rank else None))
    dump('held_rank.csv',scores)
    for k in values:
        subset=[r for r in scores if r['model']==k]
        dirs=[r['concordance'] for r in subset if r['strict']]
        print(k,len(dirs),fmean(dirs) if dirs else None,fmean(r['regret'] for r in subset))

if __name__=='__main__':
    main()
