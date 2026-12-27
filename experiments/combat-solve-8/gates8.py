"""Recompute primitive gates from public frames using the original versions.
The result binds a public digest. New exceptions recheck all remaining axes."""
from ctx8 import *
import fixed_s5,wire6
def run():
    preflight()
    old=read(Z5/'quotes/b1-all.gz')
    late=read(Z6/'release.gz')
    check.project=wire6.OLD_PROJECT
    check.menu=wire6.OLD_MENU
    math5.POT_CODE.pop(ATT,None);math5.SINGLE.pop(28,None)
    u=fixed_s5.New('b1')
    rows=[];diff=Counter()
    try:
        for j,((r,f),p)in enumerate(zip(frames(),old,strict=True)):
            a,g=fixed_s5.fixed(f,u)
            b=a['blocks'];before=p['domain']['blocks']
            assert key(r)==p['key']
            if b!=before:diff[tuple(set(before)-set(b)),tuple(set(b)-set(before))]+=1
            rows.append(dict(key=key(r),public=r['public'],raw=b))
        print('r5',diff.most_common(10))
    finally:u.close()
    assert not diff
    math5.POT_CODE[ATT]=28;math5.SINGLE[28]=ATT
    check.menu=wire6.menu;check.project=project7;check.compare=compare7
    with prev.worker('b1')as u:
        for (r,f),a,v in zip(frames(),rows,late,strict=True):
            b,g=prev.admit(r,f,dict(key=a['key'],domain=dict(blocks=a['raw'])),u)
            assert b==v['blocks']and bool(g)==v['passed']
            a['six']=b
    bind7()
    with worker7('b1')as u:
        for (r,f),a,v in zip(frames(),rows,read(Z/'parent.gz'),strict=True):
            b,g=final_admit(r,f,dict(key=a['key'],blocks=a['six'],passed=not a['six']),u)
            assert b==v['bars']and bool(g)==v['passed']
            a['seven']=b
    save('gates.gz',rows);print(len(rows),sum(not z['seven']for z in rows))
if __name__=='__main__':run()
