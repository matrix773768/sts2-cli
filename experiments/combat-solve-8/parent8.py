"""Re-execute final S7 on its own version before modifying any common module."""
from ctx8 import *
def run():
    assert git('rev-parse','HEAD')==HEAD and git('branch','--show-current')=='research/m1-rep-9d2a'
    assert not git('diff','--cached','--name-only') and not git('diff','--name-only')
    assert git('rev-parse','HEAD^')==BASE
    for t in ('access','test_access','review7','sealed7','history'):
        assert 'exit 0 'in (Z/f'logs/ok-{t}.txt').read_text('utf8')
    domain7=read(D7/'DOMAIN.json')
    assert hashfile(H7/'release7.py')==domain7['scope']and domain7['data']==hashfile(Z7/'release.gz')
    authorized();v=prior7.locked()
    bind7()
    print(v['binary'],len(v['library']),timestamp())
    rows=authorized()
    old=read(Z6/'release.gz');scan=read(Z7/'scan/b1.gz');rel=read(Z7/'release.gz')
    past={r['donor']for r in panel()+cases()+chosen7()+read(Z4s/'selected.gz')}
    past.update(r['donor']for r in rows if r['used'])
    reserve={r['donor'] for r in rows if r['donor']not in past and r['part']=='probe'}
    assert not reserve&past
    # No held-out trajectories until pilot and selection lock. Only the common census is allowed.
    print(len(past),len(reserve),Counter(r['part']for r in rows))
    save('donors.gz',dict(exposed=sorted(past),reserved=sorted(reserve)))
    tally=Counter();out=[]
    with worker7('b1') as u:
        for j,((r,f),o,t,a)in enumerate(zip(frames(),old,scan,rel,strict=True)):
            assert t['rank']==r['rank']and key(r)==a['key']==o['key']==t['key']
            if j==0:print(list(r),list(f),list(f['board']),flush=True)
            b,g=final_admit(r,f,o,u)
            assert b==a['blocks']and bool(g)==a['passed']
            q0=0
            if g:
                menu=compare7(g,g.init,u,f)
                q,rep=u.plan(g,g.init,2)
                assert q['path'][0]in menu and len(rep)==t['reps']
                assert sha(raw(sorted(menu.items())))==t['menu']
                assert {k for k in q if q[k]!=t['quote'][k]}<={'ns'}
                tally[r['room']]+=1;q0=q['ns']
            board=f['board']
            out.append(dict(rank=r['rank'],key=key(r),passed=bool(g),bars=b,room=r['room'],targets=len(board['enemies']),roster=math5.ids(board),quote_ns=q0,used=r['donor']in past,hold=r['donor']in reserve))
            if j%1024==1023:print(j,tally,timestamp())
    assert tally=={'Normal':862,'Weak':2446}
    save('parent.gz',out)
    paths=[D7/'DOMAIN.json',D7/'LOCK.json',H7/'release7.py',Z7/'release.gz',Z7/'closed.json',Z7/'scan/b1.gz',Z7/'build/b1/service.exe',Z6/'release.gz',Z5/'quotes/b1-all.gz',access.RECEIPT,Z/'parent.gz',Z/'donors.gz',Z4s/'scope-candidate.gz',R/'configs/rep-battle-official.json',R/'configs/rep-outer-official.json']
    save('parent.json',dict(base=BASE,head=HEAD,counts=tally,inputs={p.relative_to(W).as_posix():hashfile(p)for p in paths},at=timestamp(),resources=gate(),native=read(Z6/'pre.json')['source'],version=v))
    control('Rebuild blocker intersections, native mechanics probes and public binding.',files=['donors.gz','parent.json'])
if __name__=='__main__':run()
