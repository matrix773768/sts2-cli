"""Final entry API. Veto all affected roots, including legacy intersections."""
from lock7 import *
def veto7(f):
    p=set(f['board']['potions']);k={c['kind']for c in f['deck']}
    why=[]
    if ('ViciousCard'in k or PP in p)and ('Taunt'in k or 'Tremble'in k or 'Shockwave'in k or 'VulnerablePotion'in p):
        why.append('vicious.nonattack')
    if ('RuptureCard'in k or PP in p)and ('InfernoCard'in k or 'CrimsonMantle'in k):
        why.append('rupture.turnloss')
    return why
def final_admit(r,f,prior,u):
    why=veto7(f)
    if why:return sorted(set(barriers7(r,f,prior)+why)),None
    return admit(r,f,prior,u)
def run():
    locked();sub=chosen7();out=[];old=read(Z6/'release.gz');scan=read(Z/'scan/b1.gz')
    breadth={r['rank']for r in read(Z/'breadth.gz')}
    counter=read(Z/'counter.gz')
    assert {v['name']for v in counter if 'error'in v}=={'taunt','rupture'}
    tally=Counter();removed=[]
    with worker7('b1')as u:
        for (r,f),v,t in zip(stream(),old,scan,strict=True):
            assert t['rank']==r['rank']and v['key']==t['key']==sha(raw([r['entry'],r['donor']])) and sha(raw(f))==r['public']
            blocks,g=final_admit(r,f,v,u)
            if not t['blocks']and blocks:removed.append([r['rank'],v['passed'],blocks])
            z=dict(key=t['key'],passed=bool(g),blocks=blocks)
            if g:
                menu=compare7(g,g.init,u,f)
                q,rep=u.plan(g,g.init,2)
                assert q['path'][0]in menu and len(rep)==t['reps']
                assert sha(raw(sorted(menu.items())))==t['menu']
                assert {k for k in q if q[k]!=t['quote'][k]}<={'ns'}
                if t['pp']:assert t['rank']in breadth
                tally[r['room'],t['old'],t['pp']]+=1
                z.update(retest=q['ns'],edges=q['edges'])
            out.append(z)
    print(tally,removed)
    assert not any(r['rank']==x[0]for r in sub for x in removed)
    assert len(out)==8192
    save('release.gz',out)
    save(D/'DOMAIN.json',dict(at=now(),policy=hashfile(Z/'lock.json'),scope=hashfile(H/'release7.py'),data=hashfile(Z/'release.gz'),observations=hashfile(Z/'scan/b1.gz'),branch_test=hashfile(Z/'breadth.gz'),counter=hashfile(Z/'counter.gz'),restriction='final_admit. Vicious non-attack vulnerability, Rupture start-of-turn HP loss. Keep raw scan and parent top.extract.'))
if __name__=='__main__':run()
