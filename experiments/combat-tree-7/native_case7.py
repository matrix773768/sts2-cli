"""Post-hoc public frame audit at the only native strict switch. No input to the search."""
from integral7 import flow
from policy7 import forward,verify_alt
from suffix7 import frozen
from real7 import *
def check_case(tag):
    lock()
    i,arm,witness=next(v for v in get('check/nativewitness.gz')['rows'] if v[1]=='D')
    assert i==3 and arm=='D'
    r=group('native')[i];v=get(f'native/{i}.gz')['games'];h=1
    d=v['B']['decisions'][h];s=d['public'];at=d['at']
    assert d['turn']==2 and d['life']==62 and d['path']==[82,33,5,10,18,30,0]
    assert v['D']['decisions'][h]['public']==s and v['D']['decisions'][h]['path']==[9]
    assert v['D']['tape'][:at]==v['B']['tape'][:at] and r['pots']==['EnergyPotion']
    with serve(tag)as p,ref()as alt,old.serve('v1',MODELS)as v1:
        a=flow(p,r,s,58,0,4500,12000,h,d['path'])
        altproof=frozen(v1,Reader(alt,r),s,58,0,1200,h,d['path'])
        transitions=forward(a);checks=verify_alt(a,altproof)
        assert F(a['info']['floor'])>=F(witness['fixed_L'])>F(witness['value'])
    print(a['info'],checks)
    g=t.b.Probe('g3');result={}
    try:
        for a0 in ('B','D'):
            x=v[a0];seq=g(**gg.coords(r),actions=x['tape'])
            assert seq[-1]['settled']==x['settled']
            assert [u['detail'][j]for u,j in zip(seq,x['tape'])]==x['moves']
            assert [u['paid']for u in seq[1:]]==x['events']
            result[a0]=[dict(before=seq[j]['board'],action=action,paid=x['events'][j],code=x['codes'][j])
                        for j,action in enumerate(x['moves'])if j>=at]
            assert [u['before']['turn']for u in result[a0]if u['action'].startswith('DrinkPotion')]==[2 if a0=='B'else 3]
        assert result['B'][0]['before']==result['D'][0]['before']
    finally:g.close()
    out=dict(i=i,entry=r['entry'],witness=witness,graph=a,alternate=altproof,checks=checks,visits=transitions,record=result)
    save('check/native3.gz',out)
    print(list(result['B'][0]['before']))
if __name__=='__main__':check_case('oracle1')
