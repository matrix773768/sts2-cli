"""Counterexamples on copies, independent actual-reveal observer, cold fixed path."""
from audit_f5 import *
import copy
def swapped():
    rows=[]
    with closing(port.Paired())as observer:
        for folder,source in [('perm1','c'),('perm2','p')]:
            a=get(W/folder/'autonomous.gz')
            ref=get(W/'test_b'/source/(a['case']['id']+'.gz'))['frames']
            x=next(decisions(a))
            for ticket in (554721,1981003):
                z=get(W/folder/f'world{ticket}.gz')
                y=next(decisions(z))
                w=z['result']['world']
                assert y==x and len(x['commit'][0])==1
                obs=observer(**pv.hdr(z['b']),actions=w['tape'],ticket=ticket,init=True)
                assert obs[-1]['settled']==w['settled'][0]['hp']
                assert obs[0]['board']==ref[0]['board']==w['depth']['root'][0]
                assert obs[0]['detail']==ref[0]['detail']==w['depth']['root'][1]
                assert obs[0]['deck']==ref[0]['deck']
                evidence=[]
                for i in range(min(len(obs),len(ref))-1):
                    assert obs[i]['board']==ref[i]['board']and obs[i]['detail']==ref[i]['detail']
                    assert obs[i+1]['index']==ref[i+1]['index']
                    if obs[i+1]['board']!=ref[i+1]['board']:
                        evidence=[obs[i+1]['board'],ref[i+1]['board']]
                        break
                different=bool(evidence)
                kind='same'
                if different:
                    kind=','.join(k for k in evidence[0] if evidence[0][k]!=evidence[1][k])
                rows.append(dict(case=z['case']['id'],ticket=ticket,mode=source,unchanged=sig(y),observed=int(different),
                    step=i+1,fields=kind,real=sig(evidence[1])if different else '',swapped=sig(evidence[0])if different else ''))
                record(W/'hidden'/f'{ticket}-{source}.gz',dict(swapped=obs,change=evidence,root=y))
    print('hidden',[(r['case'],r['step'],r['fields'])for r in rows],flush=True)
    assert all(any(r['observed']for r in rows if r['mode']==k)for k in 'cp')
    table('SWAP',rows)

def negative(p):
    rows=[]
    z=get(W/'bench1/c/w1481Normal.gz')
    old=sig(z)
    def reject(name,edit,stage,call):
        mutant=copy.deepcopy(z)
        edit(mutant['result']['world'])
        assert sig(mutant)!=old
        dst=W/'attacks'/(name+'.gz')
        if dst.exists():assert get(dst)==mutant
        else:record(dst,mutant)
        try:call(mutant)
        except AssertionError as e:
            assert stage in str(e),(name,str(e))
            rows.append(dict(kind=name,original=old,mutant=sig(mutant),rejected=str(e)))
            return
        raise AssertionError(('accepted corruption',name))
    def target(w):
        row=w['settled'][0]['actions'][0]
        assert 'target: Some(' in row[2]
        row[2]=row[2].split('target:')[0]+('target: Some(0) }'if 'Some(0)'not in row[2]else'target: Some(1) }')
    reject('target',target,'binding',lambda m:replay(p,m))
    def crossing(w):
        e=w['por']['additional'][0]
        assert e['chosen']==e['actions'][0]
        e['values'][1]=e['values'][0]+1.5
    reject('margin',crossing,'quote source',lambda m:audit(p,m))
    def extend(w):
        w['search_log'][0]['f5']['commit'].append(w['tape'][1])
    def boundary(m):
        l=m['result']['world']['search_log'][0]
        path=l['f5']['commit']
        for r in l['prefixes']:
            if 'event'in r:
                trigger=r['prefix']+[r['reveal_action']]
                if path[:len(trigger)]==trigger:
                    assert len(path)==len(trigger),('reveal',r['event'],path)
    boundary(z)
    reject('overrun',extend,'reveal',boundary)
    def direct(m):
        frames=get(W/'test_b/c/w1481Normal.gz')['frames']
        certify(m['result']['world']['search_log'][0],group(m)[0],m['b'],p.lab.lanes['JB'],frames,Counter())
    reject('overrun-submit',extend,'submission',direct)
    assert sig(z)==old
    from exchange5 import strict
    for vals,expected in [([1.,2.],0),([1.,2.000001],1),([None,8],0),([1,None],0),([0,2,2],1)]:
        choices=list(range(len(vals)))
        assert challenge(choices,vals)==expected==strict(choices,vals,1)
    if not (D/'NEGATIVE.csv').exists():table('NEGATIVE',rows)
    print('tamper',rows[0]['rejected'],len(rows),flush=True)
def forced(p):
    z=get(W/'pay1/fixed.gz')
    w=z['result']['world']
    u,frames=replay(p,z)
    assert w['tape'][:3]==[7,2,4]and w['search_log'][0]['step']==3
    b=frames[2]['board']
    assert b['block']==10 and b['energy']==1 and frames[3]['board']['hp']==b['hp']
    ledger=Counter();extras=group(z)
    lane=p.lab.lanes['JB'];lane.clock=Counter()
    for l,ix in zip(w['search_log'],decisions(z),strict=True):
        assert certify(l,extras[l['step']],z['b'],lane,frames,ledger)==ix['commit'][0]
    if not (W/'forced/audit.gz').exists():record(W/'forced/audit.gz',dict(native=u,frames=frames,ledger=ledger))
    print('forced',u['settled'],frames[2]['detail'],flush=True)
if __name__=='__main__':
    setup()
    with closing(pv.Verify())as p:
        negative(p);forced(p);swapped()
