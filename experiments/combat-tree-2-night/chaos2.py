"""Exact queue compression for the first observed triple. Never used for ranking."""
from hanging import *
def next_frame(g,s,a,u,hp,nf):
    if not (a==82 and s[29]==43 and 'board'in nf):
        return fallback(g,s,a,u,hp,nf)
    b=nf['board']
    hand=g.bin(b['hand']);bag=g.bin(b['top'])+sum(n*g.bit(c)for c,n in b['bag']);pile=g.bin(b['discard'])
    t=u.call(g,'observed',s,a,hand,bag,pile)
    if t==['full']:return env().edge8(g,s,a,u,hp,nf)
    c,d,n,*rows=map(int,t)
    assert len(rows)==388*n and n>0 and sum(max(0,a-b)for a,b in nf['paid'])==c
    keep=Counter()
    for i in range(0,len(rows),388):
        wt=rows[i];z=tuple(rows[i+1:i+388])
        assert (hand,bag,pile)==z[:3]
        if z[123]!=b['hp']:continue
        try:env().project8(g,z,b)
        except AssertionError:continue
        keep[z]+=wt
    assert len(keep)==1,(n,d)
    (row,w),=keep.items()
    assert 0<w<=d
    u.hits=getattr(u,'hits',0)+1
    return row,c,w,d
def launch():
    ready48()
    ferryhard.visible=next_frame
def test(tag='v46',src='chain49'):
    launch()
    rerun(tag,src,['35_5'],enter48,script='chaos2')
def verify(tag='v46',src='chain49'):
    launch()
    with observe(tag)as u:
        seen=set();out=[]
        for arm in get(src+'/plan.json')['arm'].split():
            k='35_5';v=get(f'{src}/{k}-{arm}.gz')
            assert v['ok']
            for i,step in enumerate(v['steps']):
                if step['a']!=82:continue
                s=tuple(step['s'])
                if s in seen:continue
                seen.add(s);g=enter48(grab(k))
                start=now()
                q=env().edge8(g,s,82,u,s[123],step['frame'])
                ms=(now()-start)/1e6
                assert q[0]==(tuple(v['steps'][i+1]['s']) if i+1<len(v['steps'])else None)
                assert q[1]==step['paid'] and q[2]*step['den']==q[3]*step['num']
                print(arm,i,round(ms,2),q[2:],flush=True)
                out.append(dict(key=k,arm=arm,step=i,num=q[2],den=q[3],cpu_wall=ms))
        assert out
        table('TRINKET.csv',out)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
