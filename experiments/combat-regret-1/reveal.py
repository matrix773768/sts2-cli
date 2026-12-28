"""Expand legal deterministic sequences in a separate process up to an observation or victory."""
from study import *
def show(ix,h,sv,support):
    r=rows('panel')[ix%128];q=read('panel',ix)[1][h]
    orig=[list(a[19].to_bytes(a[20],'little'))for a in q['a']]
    rd=Reader(support,r);out=[];ticks=0
    def walk(s,a,c):
        nonlocal ticks
        assert len(a)<16
        for u in rd.menu(s):
            paid,draw,turn,d,law=rd.step(s,u);ticks+=1
            seq=a+[u];total=c+paid
            y=next(iter(law))
            if draw or turn or len(law)>1 or won(y)or y[55]:
                out.append((seq,total,len(law),int(draw),int(turn)))
            else:walk(y,seq,total)
    walk(tuple(q['s']),[],0)
    assert len(out)<=512 and len(set(bytes(v[0]) for v in out))==len(out)
    actions=[s[0]for s in out]
    assert all(v in actions for v in orig)
    new=dict(q,n=len(out),a=[[0]*19+[int.from_bytes(bytes(seq),'little'),len(seq)]for seq in actions],
             idx=actions.index(orig[q['idx']]))
    z=solve(sv,r,new,MILLION,1,1200)
    m=z['RC'][-len(out):];a=point(new,z);u=min(w[6]for w in m)
    assert all(v[1]*Q==w[2]and v[2]==w[4]for v,w in zip(out,m))
    winning=[v[0]for v,w in zip(out,m)if w[6]==u]
    record=dict(ix=ix,h=h,old=orig,paid=q['c'],steps=ticks,all=out,solutions=z,winners=winning)
    print(ix,len(orig),len(out),ticks,a['L']/Q,u/Q,winning[:5],len(winning),sum(x in orig for x in winning))
    assert a['L']==u
    save(f'cases/full/{ix}.gz',record)
def run():
    lock()
    with serve('b')as sv,ref()as support:
        for ix,h in [(189,2),(88,3)]:show(ix,h,sv,support)
if __name__=='__main__':run()
