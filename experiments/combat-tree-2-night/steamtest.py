"""One public counterexample, before and after the mid-card interrupt."""
from badlands import *
def validate():
    r=fresh()['1_7'];v=get('badlands/1_7-Q2.gz')
    assert 'TearAsunder'in v['error']
    h=v['steps'][-1];x=tuple(h['s'])
    w=env();y={}
    for label,removed in [('v12',16),('v13',11)]:
        with observe(label)as u:
            g=gate(r['frame']|v['facts']);s=tuple(h['s'])
            assert s[3]==41 and s[9] and s[15]==5
            def chain(s):
                paid,draw,turn,den,a=u.step(g,s,h['a'])
                assert len(a)==1 and a[0][0]==den
                return a[0][1]
            after=chain(s)
            assert after[15]==6 and after[385]==removed and after[9]==0
            if label=='v13':
                assert 999999999-after[385]==h['frame']['board']['enemies'][0]['hp']
                w.project8(g,after,h['frame']['board'])
            low=chain((*s[:3],57,*s[4:]))
            plain=chain((*s[:9],0,*s[10:]))
            assert low[15]==6 and low[385]==0 and plain[15]==6 and plain[385]==0
            y[label]=dict(removed=removed,post=after[385:387],lower=low[385:387],plain=plain[385:387])
    save('pulse.json',y)
    print(y)
if __name__=='__main__':validate()
