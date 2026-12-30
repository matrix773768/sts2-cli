from panelro import *
import verifyss
SS=ss.get('freeze.json')['configs']
def environment(arm='same',**kw):
    a=SS[arm]
    return conf(a['flags'],**dict(a['settings'],**{'RO1_'+k.upper():v for k,v in kw.items()}))
def once(host,r,**kw):
    q=query(r)
    tick=time.perf_counter_ns()
    x=host.wide(q,once=True,step_d=r['idx'],**kw)
    span=time.perf_counter_ns()-tick
    assert 's'in x,(r['key'],str(x)[:410])
    return dict(s=x['s'],wall=span,ns=x['ns'],a=x['a'])
def original(r):return ('case-origin/' if r['phase']=='hard' else 'origin/')+r['key']+'.gz'
def pairs(r):
    x=get(original(r))
    return x['pair']
def paths(s):return [v[0]for v in s['menu']]
def comparison(r,s):
    first=s['risk'][0][0] if s['risk']else s['j']
    order=sorted(range(len(s['menu'])),key=lambda i:(s['menu'][i][2],i))
    if r['phase']=='hard':
        y=ss.get('fixed/hf/'+r['key']+'.gz')
        ledger={v[0]:v for v in y['s']['ss']}
        assert paths(s)==paths(y['s'])and (first,s['j'])==tuple(ledger[2][1:3])
        return [first,ledger[12][1]]
    return [first]+[j for j in order if j!=first][:1]
def compact():
    with environment('b7'),closing(Client('release1'))as lab,closing(api.pv.Verify())as checkup:
        for r in entries('M'):
            k='m/'+r['id']+'.gz'
            if (OUT/k).exists():continue
            a=lab.fight(req(r),True);old=base(r)['result']
            b=a['result']
            assert all(b[t]==old[t] for t in ('tape','won','settled','arm'))
            assert b['arm']=='M'
            donor=api.pv.from_p2(checkup.probe,'dev',(r['i'],r['j']))
            checkup.independent(donor,b)
            c=verifyss.validate(orjson.loads(orjson.dumps(a)))
            save(k,orjson.dumps(a));info(r['id'],b['settled'],str(c)[:200])
def start(lane,total):
    check()
    if int(lane)==0:compact()
    with closing(Client('release1'))as lab:
        for t,r in enumerate(roots('dev')+roots('hard')):
            if t%int(total)!=int(lane):continue
            k=original(r)
            if (OUT/k).exists():continue
            with environment():a=once(lab,r)
            s=a['s'];verifyss.decision(s,Counter())
            pair=comparison(r,s)
            assert len(pair)==len(set(pair))
            save(k,orjson.dumps(dict(r=r,pair=pair,**a)))
            if t<12 or t>=48:info(t,r['key'],pair,s['j'],a['ns']/1e6)
if __name__=='__main__':
    if len(sys.argv)==1:lanes(3,'part')
    else:start(*sys.argv[2:])
