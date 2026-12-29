"""Positive and negative evidence tests. No new search or permissions."""
import copy
from panel11 import *
import coldread8 as cold
def rejected(fn):
    try:fn()
    except AssertionError:return 1
    raise AssertionError('bad record accepted')
def test():
    st=locked()
    assert get('review.gz')['lock']==st
    cases=['1Weak-001']
    z=get('physical/legacy/'+cases[0]+'.gz')['result']
    cold.settlement(z)
    cold.branches(z,Counter())
    def invalid(name):
        b=copy.deepcopy(z)
        if name=='life':
            b['settled']+=1
            cold.settlement(b)
        else:
            m=b['math']
            if name=='mass':m['quotes'][0]['report']['M'][0][10]+=10**12
            if name=='law':m['law'][0]=[2,1]
            if name=='choice':m['quotes'][0]['quote']+=1
            if name=='sampled':m['quotes'][0]['sampled']=1
            if name=='charge':m['paid'][0]+=1
            cold.branches(b,Counter())
    neg={name:rejected(lambda:invalid(name))for name in ('life','mass','law','choice','sampled','charge')}
    with closing(Tree())as lab:
        dev=api.cohort('dev',192)
        req,_=oldmath.sample('dev',*dev['1Weak'][0])
        f,=lab.p(**req,init=True,history=True)
        assert not opening(f,lab.u)[0]
        x=copy.deepcopy(f)
        x['board']['potion_slots']=[0,0]
        x['board']['potions']=['StrengthPotion','StrengthPotion']
        assert opening(x,lab.u)==(['belt.invalid'],None)
        x=copy.deepcopy(f)
        x['board']['turn']=2
        assert opening(x,lab.u)==(['opening'],None)
        for c,j in [('1Boss',103),('2Boss',0)]:
            t=lab.play(oldmath.sample('dev',*dev[c][j])[0])
            assert t['bars']and 'math'not in t and lab.proc is None
        # Neither raw IDs nor any request metadata are in the decision transport.
        assert not any(k in Tree.decide.__code__.co_names for k in ('native','seed','prefix','slot','read','get','reference'))
    data=table(DOC/'DEV_INPUTS.csv')
    assert len(data)==693 and not any(int(r['changed_life'])or r['quote']!=r['life_quote']for r in data)
    pre=[r for r in data if r['steam']!=r['steam_test'] and int(r['phase'])<7]
    post=[r for r in data if r['steam']!=r['steam_test']and int(r['phase'])==7]
    assert len(pre)==196 and len(post)==18
    assert all(r['changed_steam']=='0'and r['quote']==r['steam_quote']for r in pre)
    assert all(r['changed_steam']=='1'and r['quote']!=r['steam_quote']for r in post)
    charged=Counter()
    for r in data:
        x=get("dev/expanded/1Boss-"+r['j']+".gz")['math']
        j=0
        for q in x['quotes']:
            j+=q['length']
            if j==int(r['step']):break
        assert j==int(r['step'])
        first=q['report']['F'][q['j']][-3]
        if q['auto']:
            assert q['m']>1 and abs(first-(1000*q['fee']+int(r['quote']))*10**6)<=1,(r,first,q['fee'])
            charged['priced']+=1
            if r['steam']!=r['steam_test']:charged['late' if int(r['phase'])==7 else 'early']+=1
        else:
            # A forced singleton uses its fee. The probe can price it, but
            # that diagnostic readout did not participate in a comparison.
            assert q['m']==1 and first==q['fee']*10**9
            charged['forced']+=1
    assert charged['priced']==658 and charged['forced']==35
    dev=table(DOC/'DEV_DEPTH.csv')
    pairs=[r for r in dev if not r['gap232']]
    assert len(dev)==61 and len(pairs)==60 and [sum(int(r[k])>0 for r in pairs)for k in ('P','E58','E232')]==[53,40,46]
    info('verified',neg,save('negative.json',dict(bad_records=neg,blocked_inputs=4,feature_rows=len(data),
         dev_pairs=len(pairs),readout=charged,freeze=st,tests=digest(__file__))))
if __name__=='__main__':test()
