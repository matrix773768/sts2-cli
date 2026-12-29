"""Test binder, paired outcomes, hidden-order independence and negative records."""
from panel12 import *
import copy
import coldread8 as cold
api=inputs()
def reject(fn):
    try:fn()
    except AssertionError:return 1
    raise AssertionError('negative control accepted')
def validate(x):
    u=x['result']
    cold.settlement(u)
    c=Counter()
    if 'math'in u:
        cold.branches(u,c)
        for q in u['math']['quotes']:cross12.packed(q,c)
    else:cross12.wide(u,c)
    return c
def tests(tag,label):
    verify()
    pin=binding(tag,True)
    group=api.cohort('dev',192)
    record={}
    c=Counter()
    with closing(Live(tag)) as lab,closing(api.pv.Verify())as ver:
        for cell,j in [('1Weak',0),('1Boss',150),('1Boss',164),('1Elite',143),('2Normal',0),('2Boss',1)]:
            r=api.pv.from_p2(ver.probe,'dev',group[cell][j])
            req=api.hdr(r['prefix'])
            x=lab.run(req,inspect=True,trace=True)
            if x['status']!='complete':raise RuntimeError(x)
            u=x['result']
            ver.independent(r,u)
            c.update(validate(x))
            assert cold.physical_replay(ver.probe,req,u)==r['frame']
            if cell=='1Boss'and j==164:packed=x
            if cell=='2Normal':wide=x
            if u['arm']=='H':
                a=u['rows'][0]
                for salt in [1499,4049]:
                    plain=lab.wide(req,once=True,inspect=True,trace=True,audit_salt=salt)
                    z=plain['s']
                    for k in ('menu','j','steps','columns','laws','risk','fuel','commits','swaps','nodes','atoms'):
                        assert z[k]==a['s'][k],k
                    assert plain['a']==a['a']
                    c['permutations']+=1
            record[f'{cell}-{j}']=save(f'tests/{label}/{cell}-{j}.gz',orjson.dumps(x))
    def bad(case):
        x=copy.deepcopy(wide if case in ('mass','commit','pair','wide_hp')else packed)
        u=x['result']
        if case=='life':u['settled']+=1
        if case=='mass':u['rows'][0]['s']['laws'][0][3][0]+=0.3
        if case=='commit':u['rows'][0]['a']+=1
        if case=='pair':next(a['s'] for a in u['rows'] if a['s'] and a['s']['columns'])['columns'][0][2]+=1
        if case=='wide_hp':next(a['s'] for a in u['rows'] if a['s'] and a['s']['columns'])['columns'][0][3]=999
        if case=='packed_hp':next(a for a in u['math']['quotes']if a['report'].get('R12'))['report']['R12'][0][3]=-1
        if case=='law':u['math']['law'][0]=[2,1]
        if case=='charge':u['math']['paid'][0]+=1
        if case=='quote':u['math']['quotes'][0]['quote']+=1
        validate(x)
    neg={k:reject(lambda:bad(k))for k in ('life','mass','commit','pair','wide_hp','packed_hp','law','charge','quote')}
    info(c,neg,save(f'tests/{tag}.json',dict(code=pin['exe'],reject=neg,checks=c,records=record,source=digest(__file__))))
if __name__=='__main__':tests(*sys.argv[1:])
