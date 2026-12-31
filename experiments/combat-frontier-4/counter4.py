"""Another native observer, on the observed physical world only."""
from habitat4 import *
def audit():
    stages=get(D/'MIGRATION.json')['plan']['rows']
    pairs=rows(D/'PAIRED.csv')
    extremes=get(D/'INDEPENDENT.json')
    checks={(int(q['j']),'R')for q in pairs if int(q['FR'])!=0}
    checks.update((v[k][0],m)for m,v in extremes['outcomes'].items() for k in ('worst','best'))
    checks.add((extremes['max_ratio'][1],'P'))
    attach()
    with closing(port.Paired())as driver:
        for j,m in sorted(checks):
            for arm in ['F',m]:
                path=HOST/f'extreme/{j}-{arm}.gz'
                if path.exists():continue
                y=get(W/f'trial/0-{j}-{arm}.gz')['result']
                track=driver(**port.req(stages[j]),actions=y['tape'],init=True)
                assert track[-1]['settled']==y['settled']
                assert len(track)==len(y['tape'])+1
                evidence=port.evidence(track,y['tape'])
                t=get(HOST/f'proof/trial/{j}-{arm}.gz')['result']
                assert all(evidence[k]==t[k]for k in ('fees','paid','drink'))
                if arm not in ('T','P'):
                    for step,actual in zip(y['log'],track):
                        assert step['state'][0]==actual['board']and step['state'][1][step['a']]==actual['detail'][step['a']]
                record(path,dict(actual=track,evidence=evidence,settled=y['settled']))
    low=extremes['outcomes']['R']['worst'][0]
    x,y=[get(HOST/f'extreme/{low}-{m}.gz')for m in 'FR']
    assert x['settled']-y['settled']==extremes['outcomes']['R']['worst'][1]
    print(low,x['evidence']['fees'],y['evidence']['fees'],len(checks),len(list((HOST/'extreme').glob('*.gz'))))
if __name__=='__main__':audit()
