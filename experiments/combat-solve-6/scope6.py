"""Final S6 entry API. Keep the frozen b1 service and all pre-veto observations."""
from lock6 import *
def veto(r):
    # Draw selection after a known put-back. A type-only choice cannot
    # identify the known copy vs the remaining identical hidden copy.
    return ('DropletOfPrecognition'in r['pots'] and
            (bool({'Headbutt',BL}&set(r['extra'])) or ATT in r['pots']))
def admit(r,f,o,u):
    assert o['key']==sha(raw([r['entry'],r['donor']])) and r['public']==sha(raw(f))
    b=set(o['domain']['blocks'])
    if b and not b<=SRC:return sorted(b),None
    if veto(r):return ['top.extract'],None
    if b:return newgame(r,f,u)
    g=BoundGame(f);compare(g,g.init,u,f)
    return [],g
def recheck():
    locked()
    scope=[];tally=Counter()
    with worker('b1')as u:
        for (r,f),old,t in zip(stream(),read(Z5/'quotes/b1-all.gz'),read(Z/'scan.gz'),strict=True):
            z,g=admit(r,f,old,u)
            assert t['key']==old['key']
            if z!=t['blocks']:assert z==['top.extract'] and not t['blocks']
            if g:
                q,m=u.plan(g,g.init,1);prior=t['quote']
                assert {k for k in q if q[k]!=prior[k]}<={'ns'}
                assert len(m)==t['reps']
                assert sha(raw(sorted(compare(g,g.init,u,f).items())))==t['menu']
            tally[t['scope'],r['room'],bool(g)]+=1
            scope.append(dict(key=t['key'],blocks=z,passed=bool(g)))
    print(tally)
    assert len(scope)==8192
    save('release.gz',scope)
    save(D/'DOMAIN.json',dict(at=now(),policy=hashfile(Z/'lock.json'),scope=hashfile(H/'scope6.py'),
        data=hashfile(Z/'release.gz'),observations=hashfile(Z/'scan.gz'),branch_test=hashfile(Z/'breadth2.gz'),
        restriction='top.extract before binding. No policy changes or replacements.'))
if __name__=='__main__':recheck()
