"""Matched-J counterfactual bookkeeping without changes to any observation, label or weight."""
from service1 import *
from statistics import fmean
def active(r,seed):
    n=r['C'];j=seed
    if n<j-1:return n
    return int(j==3)+max(0,n-j-1)
def main():
    safe(True);gc.disable();p=Z/'main';rows=load(read(p/'checked.json')['readout'])
    pairs=defaultdict(dict);shared=Counter();allg=Counter();both=Counter();project=Counter();own=Counter()
    intervals=[];sus=Counter()
    for r in rows:
        g=r['room'];kind=r['kind']
        if kind=='shared':
            shared[g]+=r['C'];allg[g]+=r['C'];continue
        if kind=='extra':continue
        # Resolve singles by adjacency in the blind frame below, never by outcome.
        pairs[r['entry']][kind[-1]]=r
        if kind.endswith('_G'):
            allg[g]+=r['C']
            own[g]+=sum(i!='-' for i in r['shadow'])
    queue=None
    for entry,group in sorted(pairs.items()):
        if len(group)==2:
            assert queue==None
            duo=group
        elif queue is None:queue=group;continue
        else:duo={**queue,**group};queue=None
        a,b=duo['E'],duo['G']
        assert all(a[k]==b[k] for k in ('source','room','block','stratum','enc'))
        assert abs(a['entry']-b['entry'])<=1
        g=a['room'];project[g]+=active(b,a['J']);both[g]+=active(a,a['J'])
        intervals.append([a['unit'],b['unit'],a['J'],a['end'],a['turn'],b['C'],active(b,a['J'])])
    assert queue==None and len(intervals)==448
    for r in rows:
        if not r['actions']:continue
        for j,change in enumerate(r['actions']):
            name=change['tag'].split('/')[0]
            if name not in ('exhaust','block'):continue
            lo=change['step']+min(q[0] for q in change['cards'])
            onward=[e for e in r['events'] if e['state']=='strict' and e['tag']==name and e['at'][0]>=lo]
            direct=[e for e in onward if any(e['source']==c[1] or e['use']==c[1] for c in change['cards'])]
            sus['fragments']+=1;sus['same_family']+=bool(onward);sus['same_id']+=bool(direct)
            if any(r['mask'][k]=='Y' for e in direct for k in e['post']):sus['same_id_suffix']+=1
    ref=stable(p/'matched.json.gz',intervals)
    report={g:dict(shared=shared[g],original=allg[g],own_J=shared[g]+own[g],matched_J=shared[g]+project[g],fixed_E=shared[g]+both[g]) for g in TIERS}
    print(report,sus)
    emit('sensitivity.json',dict(rooms=report,matched=ref,strict=sus))
if __name__=='__main__':main()
