"""Fresh proofs from the emitted tapes. Does not run any chooser."""
from lockss import *
import copy
from verifyss import cold,decision,validate
from backcheck import review
reject=hp.verify12.reject
def membership():
    z=get('sample.json');reg=nine.old.get('registry.json')['worlds']
    sets={};ids=set()
    for role,keys in z['roles'].items():
        a=sets[role]=set()
        nums=set()
        for key in keys:
            assert key not in ids;ids.add(key);r=z['keys'][key]
            assert r['group']==role and r['id']==key
            i=r['i'];w=reg['dev'][i]
            assert r['donor']==sha(raw(w))[:16]
            if i in nums:continue
            nums.add(i)
            code=register8.ids.four(w)
            assert len(code)==4 and not code&a
            a.update(code)
            assert r['prefix']==digest(nine.old.OUT/f'p2/dev/{i:04}.gz')
        assert len(nums)==dict(explore=64,tune=32,held=96)[role]
    allcodes=set.union(*sets.values());assert len(allcodes)==4*192
    assert set(z['keys'])==ids
    for name,cohort in reg.items():
        if name=='dev':continue
        assert all(not (register8.ids.four(w)&allcodes)for w in cohort)
    assert set(get('fit/weights.json')['donors'])<=set(z['keys'][k]['donor']for k in z['roles']['explore'])
    return {k:len(w)for k,w in sets.items()}
def complete(x,total):
    z=x['result']
    assert z['settled']>=0 and z['won']==(z['settled']>0)
    assert z['paid']==sum(z['fees']) and len(z['fees'])==len(z['tape'])
    assert z['drink']>=0 and z['discard']>=0
    if 'rows'in z:assert [row['a']for row in z['rows']]==z['tape']
    total.update(validate(x))
def negatives(refs,trace=None):
    def tamper(what,key):
        y=copy.deepcopy(refs[key])
        s=y['result']
        if what=='hp':s['settled']+=1
        elif what=='payment':s['fees'][0]+=1
        elif what=='move':s['rows'][0]['a']+=1
        elif what=='risk':next(r['s']for r in s['rows']if r['s']and r['s']['columns'])['columns'][0][3]=511
        elif what=='charge':s['math']['paid'][0]+=1
        elif what=='partition':s['math']['law'][0]=[3,2]
        elif what=='value':s['math']['quotes'][0]['quote']+=1
        elif what=='pair':next(r['s']['ss']for r in s['rows']if r['s']and isinstance(r['s'].get('ss'),dict))['adopt']+=1
        elif what=='payment_total':s['paid']+=1
        else:raise KeyError(what)
        complete(y,Counter())
    neg={}
    for k,events in [('H',['hp','payment','move','risk']),('M',['charge','partition','value']),
                      ('P',['payment_total']),('duel',['pair'])]:
        if k not in refs:continue
        for n in events:neg[n]=reject(lambda:tamper(n,k))
    if trace is not None:
        def alter(n):
            y=copy.deepcopy(trace)
            if n=='mass':y['s']['laws'][0][3][0]+=.25
            if n=='backup':y['s']['ss'][11][3][0]+=1.
            if n=='edge':
                e=next(a[-1][0]for q in y['trace']['tree']for a in q[4]if a[-1]);e[0]+=.01
            review(y)
        for k in ('mass','backup','edge'):neg[k]=reject(lambda:alter(k))
    return neg
def cold_native(group,phase,serial,total):
    if group=='held':
        freeze=locked()
        assert phase==freeze['phase']
        digest0=digest(OUT/'freeze.json')
        methods=sorted(freeze['combat']+['P'])
    else:digest0=None
    c=Counter();bad=[];refs={};raw={};seen=set()
    path=f'verify/{phase}/native-{serial}.json'
    if (OUT/path).is_file():return
    with closing(api.pv.g.Probe('g3'))as probe:
        for i,r in enumerate(panel(group)):
            if i%int(total)!=int(serial):continue
            guard()
            root=api.pv.from_p2(probe,'dev',(r['i'],r['j']))
            q=req(r);assert q==api.hdr(root['prefix'])
            f=f"native/{phase}/{r['id']}.gz"
            x=get(f);raw[f]=digest(OUT/f)
            if digest0:
                assert x['receipt']==digest0 and x['tag']==freeze['tag']
                assert sorted(x['runs'])==methods
            assert x['r']==r and x['entry']==root['prefix']['entry'] and x['enc']==root['prefix']['enc']
            assert sorted(x['order'])==sorted(x['runs'])
            b=get('base/'+r['id']+'.gz')
            base=x['runs']['b7']
            assert base['status']==b['status']
            if 'result'in b:
                assert b['result']['tape']==base['result']['tape']
                assert b['result']['settled']==base['result']['settled']
            for name,v in x['runs'].items():
                if v['status']!='complete':
                    bad.append([r['id'],name,v.get('failed')]);continue
                t=v['result'];arm=t['arm']
                if name!='P'and 'result'in b:assert arm==b['result']['arm']
                if arm=='M'and 'result'in b:assert t['tape']==b['result']['tape']
                complete(v,c)
                assert cold.physical_replay(probe,q,t)==root['frame']
                c.update(fights=1,actions=len(t['tape']))
                c['FULL_'+arm]+=1
                if arm=='H':
                    if any(z['s']and z['s']['columns']for z in t['rows']):refs['H']=v
                    if any(z['s']and isinstance(z['s'].get('ss'),dict)for z in t['rows']):refs['duel']=v
                else:refs[arm]=v
            assert r['id']not in seen;seen.add(r['id'])
            if len(seen)%25==0:info(serial,len(seen),c['fights'])
    neg=negatives(refs)
    info(serial,c['fights'],len(bad),neg,save(path,dict(receipt=digest0,files=raw,stats=c,gaps=bad,neg=neg)))
def aggregate(group,phase):
    membership_counts=membership();saved={};c=Counter();neg=Counter();bad=[]
    for f in sorted((OUT/'verify'/phase).glob('native-*.json')):
        x=read(f)
        for k,h in x['files'].items():
            assert k not in saved and h==digest(OUT/k)
            saved[k]=h
        bad.extend(x['gaps']);c.update(x['stats']);neg.update(x['neg'])
    assert len(saved)==len(panel(group))
    if group=='held':
        assert len(bad)+c['fights']==len(saved)*(1+len(locked()['combat']))
        assert len(neg)==9
    info(phase,membership_counts,c['fights'],c['actions'],neg,len(bad),save(f'verify/{phase}/cold.json',
        dict(phase=phase,groups=membership_counts,files=saved,counts=c,negatives=neg,bad=bad)))
if __name__=='__main__':
    cmd,*a=sys.argv[1:]
    if cmd=='run':lanes(int(a[-1]),'lane',*a[:-1])
    elif cmd=='lane':cold_native(*a)
    elif cmd=='final':aggregate(*a)
    else:raise ValueError(cmd)
