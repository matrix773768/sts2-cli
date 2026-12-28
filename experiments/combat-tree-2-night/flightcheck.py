"""Native strength cross-check on a public development opening. No labels or seeds in action choice."""
from normal import *
def obtain(ids):
    w=env();t=base()
    import match8
    rows=t.get(ids)
    view=t.access.load_dev()
    for r in rows:
        t.access.require_dev(view,r['entry'],r['donor'])
        assert r['rank']in get('night-dev.json')['tune']and not blocked(r)and t.key(r)==oldrows()[r['rank']]['key']
    v=match8.actual(rows)
    return {r['rank']:dict(rank=r['rank'],prefix=v[r['entry']]['request'],frame=v[r['entry']]['f'])for r in rows}
def test(label,part):
    w=env();r=obtain(['30210'])['30210']
    from life8 import Life
    from match8 import open_live
    p=Life();events=[]
    try:
        with observe(label)as u:
            f=open_live(p,r['prefix'])
            assert all(f[k]==a for k,a in r['frame'].items())
            g=enter(f);s=g.init
            for _ in range(28):
                menu=w.compare8(g,s,u,f)
                turn=f['board']['turn']
                if part=='hold':
                    if s[27]==19:a=81
                    elif 33 in menu:a=33
                    elif 9 in menu and not any(e['a']==9 and e['turn']==turn for e in events):a=9
                    else:a=0
                else:
                    if s[27]==19:a=81
                    elif 33 in menu:a=33
                    else:a=0
                assert a in menu
                nf,=p(actions=[menu[a]])
                after,fee,n,d=w.edge8(g,s,a,u,f['board']['hp'],nf)
                assert n and d and fee==sum(max(0,b-e)for b,e in nf['paid'])
                events.append(dict(turn=turn,frame=nf,paid=fee,s=s,a=a,index=menu[a],num=n,den=d))
                print(turn,a,s[114],s[22],fee,after and after[114],flush=True)
                if after is None or (a==0 and s[114]):break
                f=nf;s=after
    finally:p.close()
    save('compare/strength-'+part+'.gz',dict(label=label,root=r,events=events))
if __name__=='__main__':test(*sys.argv[1:])
