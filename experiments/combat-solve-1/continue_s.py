"""One real continuation per arm per fixed public prefix. No hidden input to engine."""
from frozen import *
from ctxs import check
import cold4
ALL=['J','T1']
def play(p,u,m,r,k):
    inp,tape,f,g,s=cold4.prefix_check(p,m,r)
    t=16;hp=r['hp'];prefix=len(tape)
    row=dict(tape=tape.copy(),parts=[],edges=[],start=prefix)
    u.clear();a=clock2(u,p)
    try:
        while s is not None:
            st=live3.pack(g,s)
            if not row['parts']:assert raw(st)==raw(r['st'])
            assert t>0 and hp>0 and len(row['tape'])<180
            q=ask(u,st,g.mask,CFG[k],2,t,hp)
            if not q['path']:raise ValueError('unresolved public quote')
            row['parts'].append(dict(st=st,hp=hp,t=t,at=len(row['tape']),quote=q))
            codes=[live3.WORDS.index(x)for x in q['path'].split()]
            for i,code in enumerate(codes):
                assert code!=14 or hp>3
                menu=check.compare(g,s,m,f)
                [(act,index)]=[(act,v)for act,v in menu.items()if live3.encode(g,act)==code]
                nf,=p(actions=[index])
                s,c,w,d=check.audit_edge(g,s,act,m,hp,nf)
                row['edges'].append(dict(public=sha(raw(f)),act=act,code=code,c=c,w=w,den=d))
                hp-=c;f=nf;row['tape'].append(index)
                if code==6:t-=1
                if code in (6,13)or s is None:
                    assert i==len(codes)-1 or hp==0
                    break
            else:raise ValueError('unfinished fragment')
        u.clear()
        tm=cost2(a,clock2(u,p))
        v=battles.verify_physical(p,inp,row)
        assert 64-v['loss']==hp and not v['potions']
        return dict(**v,**tm,arm=k,row=row,suffix=r['hp']-hp)
    except Exception:
        return dict(error=battles.traceback.format_exc()[-1600:],arm=k,row=row)
def main():
    locked()
    p=Probe('g3');m=Unit('w');u=Engines('curve')
    try:
        for j,r in enumerate(read(Zs/'new.gz')[:8]):
            out=f'physical/{j}.gz'
            if (Zs/out).exists():continue
            gate();runs={k:play(p,u,m,r,k)for k in (ALL if j%2==0 else ALL[::-1])}
            puts(out,dict(name=r['name'],runs=runs))
            print(r['name'],[(k,v.get('suffix'),v.get('dead'),v.get('cpu'),v.get('error','')[-420:])for k,v in runs.items()])
            if any('error'in v for v in runs.values()):break
    finally:u.close();m.close();p.close()
if __name__=='__main__':main()
