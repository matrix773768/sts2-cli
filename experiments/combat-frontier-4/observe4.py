"""Reproduce a survey and a public inventory update with a separate native driver."""
from habitat4 import *
from math import comb
def mix(x):
    mask=2**64-1
    x=(x+0x9e3779b97f4a7c15)&mask
    x=((x^(x>>30))*0xbf58476d1ce4e5b9)&mask
    x=((x^(x>>27))*0x94d049bb133111eb)&mask
    return x^(x>>31)
def main():
    attach()
    r=dev()[33];x=get(W/'field/F-33.gz')['result'];a=x['log']
    t=next(t for t in a[0]['ledger']['trials']if t['id']==4)
    assert t['accepted']and t['pre']
    with closing(port.Paired())as probe:
        root=probe(**port.req(r),actions=[],ticket=0x34225,init=True)
        stages=probe(ticket=t['key'],actions=t['prefix'],init=True)
        local=probe(ticket=mix(t['key']^((t['tier']+1)<<17)),actions=[t['a']],init=True)
        assert root[0]['board']==stages[0]['board']==a[0]['state'][0]
        oldpos=local[0]['board'];newpos=local[1]['board']
        assert oldpos==stages[-1]['board']
        card=oldpos['hand'][t['slot']];v=oldpos['enemies'][t['target']]
        assert card['kind']==t['name']=='PerfectedStrike' and dict(v['powers'])['Vulnerable']>0
        hit=v['hp']-newpos['enemies'][t['target']]['hp']
        assert hit==t['hit']==27 and card['damage']==6 and hit*2//3-6==t['delta'][0]==12
        real=probe(**port.req(r),actions=x['tape'][:5],init=True)
        assert all(u['board']==s['state'][0]for u,s in zip(real,a))
        assert real[2]['board']['top'][0]['kind']=='Bash'
        assert real[3]['board']['powers']==[]and real[4]['board']['powers']==[['FreeAttack',1]]
        assert all(any(w[0]==4 and w[6]>0 for w in s['ledger']['used'])for s in a[1:4])
        assert [4,'PerfectedStrike','effect']in a[4]['ledger']['renew']
        assert not any(w[0]==4 for s in a[4:]for w in s['ledger']['used'])
        captured=dict(initial=root,advance=stages,split=local,live=real)
        out=HOST/'observation.gz'
        if out.exists():assert captured==get(out)
        else:record(out,captured)
    deck=real[2]['board']['bag'];n=sum(k for _,k in deck)
    assert n==10 and sum(k for c,k in deck if c['kind']=='PerfectedStrike')==1
    eligibility=[1-comb(n-1,i)/comb(n,i) for i in (4,5)]
    print(t,eligibility)
    print([(e['ledger']['decision'],[w[6]for w in e['ledger']['used']if w[0]==4])for e in a[:5]])
if __name__=='__main__':main()
