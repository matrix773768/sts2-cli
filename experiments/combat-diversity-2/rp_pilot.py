"""No policy actions. Require negative tests and self-fill equivalence before pilot."""
from entrance import *
def main():
    safe();b=base();seq=[]
    for i in range(4):
        seq.extend(block_tasks('pilot',i)+elite_tasks('pilot',i))
        seq.extend(task('pilot',i,b['probe'][i],'E',i+4,trial=k) for k in range(2))
    assert len({t['unit'] for t in seq})==len(seq)==96
    pre=ActivePipe('preflight');tests=[];roots={};duo={};filled={};tags=Counter()
    for room in ('Boss','Elite'):
        t=next(t for t in seq if t['room']==room and t['arm']=='E')
        q,m,x=expected(t)
        for case in ('bad_uid','bad_binding','again','floor','invalid_id'):
            r=dict(q,test=case)
            if case=='floor':r['floor']-=1
            if case=='invalid_id':r['codes']=[999999]
            assert 'failure' in pre.ask(r),case
            tests.append([room,case])
        try:verify_time(t['floor'],t['floor'])
        except AssertionError:tests.append([room,'future_rejected'])
        else:raise AssertionError
    for i,t in enumerate(seq):
        q,m,z=validate(t,pre);k=t['env'];a=t['arm'];roots[t['unit']]=sig(z)
        if a=='A':filled[k]=sig(z);tags.update(envs()[k]['flags'])
        if a=='A0':assert filled[k]==sig(z)
        if t['trial']!=None:
            duo.setdefault(k,[]).append([q['battle'],q['seed'],sig(z['fields']['trace']['effective']),sig(z['opening']['hand'])])
        if i%8==0:print(i,t['room'],a,z['fields']['enc'],flush=True)
    assert len(filled)==16 and len(duo)==4
    assert all(x[0]!=y[0] and x[1:3]==y[1:3] for x,y in duo.values())
    assert any(x[3]!=y[3] for x,y in duo.values())
    print(put(Z/'pilot.json',dict(tasks=stable(Z/'pilot-list.json.gz',interleave(seq)),roots=roots,tests=tests,duo=duo,
        base=pin(Z/'base.json'),offset=pin(Z/'offset.json'),tags=tags,pre=pin(binary('preflight')))),flush=True)
if __name__=='__main__':main()
