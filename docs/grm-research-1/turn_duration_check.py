"""Extra local probes for an implicit assumption about free skills."""
from tabletop import *
def check():
    duration=js(GAME/'probe/duration.json')
    deck0=js(GAME/'deck.json')
    intents={}
    for code,(discount,t) in duration.items():
        key=next(k for k,a in deck0.items()if a[0]==int(code))
        cards=[deck0[n]for n in (key,'Deflect','DefendIronclad')]
        c=cmd(190999888+int(code),cards,[7,80,0,0,0,0,0,0,0])
        dest='probe/free-'+code
        expected=[7-cards[0][1]-int(i)for i in (False,True)]
        put(GAME/dest/'selected.json',dict(command=c,pred=expected))
        rows=dual(dest,[c],'tree')[0]
        u=next(v[3]for v in rows if v[0]==123)
        assert u in expected
        intents[code]=[discount,t,bool(expected.index(u))]
    print(intents);put(GAME/'probe/wait.json',intents)
if __name__=='__main__':
    with job('turn-free-check'):check()
