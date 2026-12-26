"""Public action-derived opening memory. No access to combat RNG or future choices."""
from compare5 import *
def ledger(k,relic,domain='dev'):
    p=Probe('g4');v=prefix(k,domain)
    actions=v['prefix']
    init=p(**v,history=True)[0]
    assert init['board']==real(k,domain)['board']
    assert relic in dict(init['board']['relics'])
    prior=init['history'];pos=len(prior);spans=[];last=None
    for t in range(len(actions)-1,-1,-1):
        step=p(**dict(v,prefix=actions[:t]))[0]
        if 'board'not in step:last=None;continue
        b=step['board']
        if relic not in dict(b['relics']):break
        pos-=1
        assert prior[pos]['turn']==b['turn']
        if last is None:
            end=prior[pos]['action']
            # Coverage limited to a directly visible final non-exhaust attack
            # with no on-kill or delayed exhaust. Do not infer a hidden trigger.
            assert end and end[0]in ('StrikeIronclad','Anger','Unrelenting')
            last=dict(stop=t,turns=b['turn'],at_end=[c['kind']for c in b['exhaust']],play=end[0])
            spans.append(last)
        last['start']=t;last['opening']=b['turn']
    assert all(s['opening']==1 for s in spans)
    p.close()
    facts=dict(at=now(),spans=spans,relic=relic,rank=k,domain=domain,public=sha(raw(prior)),
        turns=sum(w['turns']for w in spans),exhaust=sum(len(w['at_end'])for w in spans))
    print(facts);store(f'memory/{domain}/{k}.gz',facts)
if __name__=='__main__':
    for k in [27978,24306]:ledger(k,'JossPaper')
    for k in [22354,22362]:ledger(k,'Pendulum')
