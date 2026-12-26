"""Directed legal deck variant. Verify the exact physical pool seen on an empty bag draw."""
from trial import *
def test():
    z=Probe();hist=Counter();traces=[]
    for s in itertools.islice(masters('development'),610,740):
        q=dict(seed=seed(s,0,4),init=True,control=dict(enc=IDS[0],remove=[1,0],add=[['ShrugItOff',0]]))
        f,v=z(**q,actions=['E'])
        assert not v['board']['bag']
        if 'R'not in v['menu']:continue
        actions=['D','R']if 'D'in v['menu']else ['S0','R']if 'S0'in v['menu']else ['R']
        part=z(actions=actions);u=([v]+part)[-2]['board'];y=part[-1]['board']
        pool=counts(u['discard']);kept=change(counts(u['hand']),7,-1)
        r=counts(y['bag'],True);h=counts(y['hand'])
        x=sub(h,kept)
        assert min(x)>=0 and sum(x)==1 and sub(pool,x)==r and not r[7]and not x[7]
        assert counts(y['discard'])==change(Z,7,1)
        assert y['energy']==u['energy']-1 and y['block']==u['block']+8
        hist[hand(pool)+'>'+hand(x)]+=1
        traces.append(dict(q=q,actions=['E']+actions,frames=[f,v]+part,pool=pool,x=x))
    assert len(traces)>30
    z.close()
    print(len(traces),len(hist),store('qa/empty.gz',traces),now())
if __name__=='__main__':test()
