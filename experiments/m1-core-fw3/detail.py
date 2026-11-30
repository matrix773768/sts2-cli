"""Compute matched uncertainty for sparse outcomes and substitution/throughput diagnostics."""
import csv
import gzip
import json
import statistics as stat
from collections import Counter
from pathlib import Path
from confirm import BASE, HERE, NIGHT, digest, write


def main():
    ledger=json.loads((HERE/'ledger.json').read_bytes())
    cp=ledger['checkpoints']
    curves=json.loads((NIGHT/'curve.json').read_bytes())
    evs=json.loads((NIGHT/'evals.json').read_bytes())
    start=cp[0]['update']
    dev={e['update'] for e in evs if e['update']>start}
    overhead=[]
    for a,b in zip(cp,cp[1:]):
        lo,hi=a['update'],b['update']
        window=curves[lo:hi]
        deltas=[]
        for step in dev:
            if lo+1<step<hi:
                neighbours=[curves[j-1]['wall'] for j in (step-1,step+1) if j not in dev]
                if neighbours:deltas.append(curves[step-1]['wall']-stat.mean(neighbours))
        metrics=dict(evaluations=sum(lo<u<=hi for u in dev),
                     median_extra_eval_body_s=stat.median(deltas),
                     mean_extra_eval_body_s=stat.mean(deltas),
                     median_body_s=stat.median(u['wall'] for u in window))
        overhead.append(metrics)
    panels={}
    for mode in ('greedy','stochastic'):
        arms=[]
        for arm in ('FW2','FW3'):
            rs=json.loads(gzip.decompress((HERE/f'paired-{arm}-{mode}.json.gz').read_bytes()))
            assert all('act' in r and 'floor' in r and r['job']['mode']==mode for r in rs)
            arms.append(rs)
        assert [(r['seed'],r['rng']) for r in arms[0]]==[(r['seed'],r['rng']) for r in arms[1]]
        transitions={}
        for key,fn in [('win',lambda r:r['status']=='Victory'),('act2',lambda r:r['act']>=2),('act3',lambda r:r['act']>=3)]:
            ct=Counter((fn(a),fn(b)) for a,b in zip(*arms))
            transitions[key]=[ct[True,False],ct[False,True],ct[True,True],ct[False,False]]
        # If zero discordant pairs are observed, |risk difference| <= P(discordance).
        # One-sided 95% exact binomial upper limit for the latter yields a conservative interval.
        bounds={}
        for k,(lost,gained,_,_) in transitions.items():
            if not lost+gained:
                hi=1-.05**(1/len(rs))
                bounds[k]=[-hi,hi]
        panels[mode]=dict(n=len(rs),pairs_loss_gain_both_neither=transitions,zero_discordance_95=bounds,
            trunc_end_FW3=dict(Counter(r['end']['phase'] for r in arms[1] if r['status']=='Truncated')))
    through=list(csv.DictReader((HERE/'throughput.csv').open()))
    speed=[dict(period=k,dps=sum(int(r['effective']) for r in rows)/sum(float(r['wall_s']) for r in rows))
           for k,rows in [('first_100_logged_updates',through[:10]),('last_100_logged_updates',through[-11:-1])]]
    scores=[e for e in evs if e['update']>start]
    peak=max(scores,key=lambda e:(e['status'].get('Victory',0),e['reach'][2],e['reach'][1],e['mean_floor']))
    sibling=NIGHT.parent/'outside-fixed'
    old_curve=json.loads((sibling/'curve.json').read_bytes())
    overlap=old_curve[-1]['update']
    by_update={e['update']:e for e in scores}
    common_evals=0
    for e in json.loads((sibling/'evals.json').read_bytes()):
        if e['update'] in by_update:
            assert e['weights']==by_update[e['update']]['weights']
            common_evals+=1
    for step in range(start+1,overlap+1):
        name=f'visits-{step:06}.gz'
        assert json.loads(gzip.decompress((sibling/name).read_bytes()))==json.loads(gzip.decompress((NIGHT/name).read_bytes()))
        assert curves[step-1]['counts']==old_curve[step-1]['counts']
    replayed=old_curve[-1]['total']-cp[0]['total']
    raw_overlap=dict(end_update=overlap,updates=overlap-start,matched_eval_hashes=common_evals,
        decisions=replayed,beyond_prior_endpoint=cp[-1]['total']-old_curve[-1]['total'],
        A_worlds=sum(u['tasks']['A']['n'] for u in curves[start:overlap]),
        A_wins=sum(u['tasks']['A']['status'].get('Victory',0) for u in curves[start:overlap]))
    write('detail.json',dict(evaluation_overhead=overhead,panels=panels,throughput_windows=speed,
        overlap_with_prior_FW2_tail=raw_overlap,
        dev_best_with_no_weights=peak,night_dev_attempts=sum(e['n'] for e in scores),
        night_dev_wins=sum(e['status'].get('Victory',0) for e in scores),
        reference=dict(file='../m1-core-fw2/evidence/'+BASE.name,sha256=digest(BASE),decisions=cp[0]['total']),
        chosen_overnight=cp[2]['file'],continuation='../m1-core-fw2/evidence/'+BASE.name))


if __name__=='__main__':main()
