"""Independent last-pass leakage and negative checks. No games added to results."""
import transfer2 as oldplan
from orchard import *
import nodeview
from copy import deepcopy
def taps(build,row,state,cfg,trial):
    # The public search cannot listen to a future result. Vary the optional
    # post-decision salt and the request-only provenance. Keep all tree fields.
    # Use the actual C/Rust binary under the same options as in deployment.
    terms=[]
    for k in range(3):
        test=dict(code=list(row['code']),state=list(row['state']),
            history_key=123000+k,future_slot='forbidden'+str(k),salt=number('non-input',k))
        seed=(0,7345143951,755101192)[k]
        with service(build)as p:
            x=quote2(p,test,cfg,flags=1+2+4,s=state,shift=seed,n=int(trial and k>0))
        d=decode(x)
        assert d['length']>0 and d['sampled']==0
        report={name:data for name,data in x.items()if name not in ('Y','D','I','wall','ns')}
        report['D']=x['D'][0][:10]+x['D'][0][16:]
        report['I']=x['I'][0][1:2]+x['I'][0][4:]
        terms.append((sha(raw(report)),x.get('Y',[]),d['m'],len(x.get('O',[])),len(x.get('U',[]))))
    assert len({t[0]for t in terms})==1 and not terms[0][1]
    if trial:assert len(terms[1][1])==len(terms[2][1])==terms[0][2]
    return dict(build=build,input=sha(raw([row['code'],row['state'],state])),tree=terms[0][0],
        count=terms[0][2],arcs=terms[0][3],updates=terms[0][4],post=int(trial),changed=int(terms[1][1]!=terms[2][1]))
def audit(name='curtain'):
    assert oldplan.spec()==get('transfer.json')
    grid=oldplan.contestants()
    pairs=[]
    for row in oldplan.roots()[::18]:
        pairs.append(taps('v30',row,row['state'],grid['E58'],True))
    for k,src,a in [('46_8','north','Tree'),('48_7','south','Press'),('57_7','south','Rotate'),
                    ('59_7','south','Press'),('56_3','skill55c','Press')]:
        path=OUT/src/f'{k}-{a}.gz'
        if not path.exists():print('not present',k);continue
        z=get(path)
        if not z['ok']:print('unsupported',k);continue
        for c in (z['calls'][0],z['calls'][len(z['calls'])//2]):
            pairs.append(taps(z['build'],z['initial'],z['steps'][c['index']]['s'],Setup(**z['cfg']),False))
    assert len(pairs)>=16 and sum(t['changed']for t in pairs)>1
    path=OUT/'taste/public.jsonl.gz'
    n=nodeview.inspect_file(path,executable('v32'),G1,'first')
    assert sum(n.values())==265
    q=next(q for q in nodeview.read(path) if q['evidence']['menu'])
    failures=[]
    for k in ('salt','mass','negative','paid','value','label','pending','id','future'):
        altered=deepcopy(q)
        e=altered['evidence'];a=e['menu'][0]
        if k=='salt':altered['input']['execution_ticket']=7
        if k=='mass':a['mass']['fixed']+=0.5
        if k=='negative':a['mass']['fixed']=-3
        if k=='paid':a['tree_payment']+=1
        if k=='value':e['value']+=0.4
        if k=='label':altered['repayment']['G1'][0]=-40
        if k=='pending':e['incoming']['group_pending']=2
        if k=='future':altered['input']['decision']['zones'].append('0'*32)
        altered['id']='wrong' if k=='id'else nodeview.digest(nodeview.raw([altered['input'],e['incoming'],e['menu']]))[:24]
        try:nodeview.validate(altered)
        except AssertionError:failures.append(k)
        else:raise AssertionError(k)
    z=dict(cases=pairs,nodes=n,rejected=failures)
    dest=OUT/(name+'.json')
    if dest.exists():assert get(dest)==z
    else:save(dest,z)
    print(len(pairs),sum(t['arcs']for t in pairs),sum(t['changed']for t in pairs),n,failures)
if __name__=='__main__':audit(*sys.argv[1:])
