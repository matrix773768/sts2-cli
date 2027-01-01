"""Milestone record for the public mechanism queries and early continuation experiments."""
from hub7 import *
from gap7 import raw_est,costpack
def twin():
    totals=Counter()
    for x,y,expected in [('viewcost','fullcost',10),('branchB','branchA',16)]:
        count=0
        for p in (W/x).glob('*.gz'):
            count+=1
            m=get(p);n=get(W/y/p.name);assert m['item']==n['item']
            for a,b in zip(m['measurements'],n['measurements'],strict=True):
                a.pop('time');b.pop('time')
                assert not a['job']['full']and b['job']['full']
                b['job']['full']=False
                assert a==b,compare.delta(a,b)
                for col in a['evidence']:
                    for t in col:
                        totals[x+'_samples']+=1;totals[x+'_steps']+=t['n']
                        if 'adapt'in t:
                            r=t['reopened']
                            assert len(t['adapt'])==r[1]
                            for i,turn,actions,est,pick,valid in t['adapt']:
                                assert actions[pick]==t['tape'][i]
                                totals['valid']+=int(valid)
                                if valid:
                                    scores=[sum(c)for c in est]
                                    choice=max(range(len(est)),key=lambda i:scores[i]+(len(est[i])if i==0 else 0))
                                    assert choice==pick
                            totals.update(adapted=r[4],attempt=r[1],inner=r[3],sub=r[2])
        assert count==expected
    print(totals)
    return totals
def exposure():
    out=[]
    for o in get(H/'diagnose.json')['rows']:
        i=o['index'];x,c=costpack(i,'lossPricing')
        d,_=raw_est(i,'lossAnchor')
        common=st.fmean(d);se=st.stdev(d)/len(d)**.5
        out.append(dict(i=i,id=o['id'],step=o['j'],turn=o['turn'],a=o['a'],b=o['b'],wordA='.'.join(map(str,o['words'][0])),
            wordB='.'.join(map(str,o['words'][1])),hpA=o['actual'][0],hpB=o['actual'][1],ref=common,se=se,
            lower=common-1.96*se,upper=common+1.96*se,refN=len(d),**{k:st.fmean(col)for k,col in x.items()}))
    table('LOSSES',out)
def mark():
    count=twin()
    exposure()
    files=[H/'hand.json',H/'hand_plus.json',D/'HAND.csv',D/'HAND_TEST.csv',D/'ALLOCATION.csv',D/'LOSSES.csv',H/'masks.json',H/'masks.gz',H/'build/replan1/pin.json']
    stamp('PHASE3A',dict(scope='F4 exact pair, F3 draw operators, native real execution via Watch. Two-turn capacity under forecast conditions.',
        validation=count,operator=get(H/'hand_plus.json'),
        result='F4 gap signs including ties 288/288. F3 operators verified. Native trigger 516/603 continuations. Restoring fine resources changed few final choices. Cannot claim benefit from local allocation alone.',
        turn='Try using future resource differences when proposing routes, and reassess post-draw action after independent information.'),
        files,modules=['supply7.py','shelf7.py','passage7.py','allocation7.py','windows7.py','recourse7.rs','deeper7.py','losses7.py','ledger7.py'])
if __name__=='__main__':mark()
