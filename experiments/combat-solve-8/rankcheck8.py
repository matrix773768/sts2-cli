"""Exhaustive rank test at every visited decision, including unplayed alternatives."""
from match8 import *
def run(tag,source,arm,schedule='early'):
    bind8()
    v,pool,entries=inputs(schedule)
    p=Life();out=[]
    try:
        with worker8(tag)as u:
            for j,r in enumerate(pool):
                x=entries[r['entry']]
                file=read(Z/f'paired/{source}/{j}.gz')
                ref=file['results'][arm];assert file['key']==key(r)
                f=open_live(p,x['request'])
                g=Game8(f);s=g.init
                for k,(i,a)in enumerate(zip(ref['tape'],ref['codes'],strict=True)):
                    actions=compare8(g,s,u,f)
                    assert actions[a]==i
                    stats=list(map(int,u.call(g,'rankcheck',s)))
                    out.append((j,k,*stats))
                    nf,=p(actions=[i])
                    s,c,w,d=edge8(g,s,a,u,f['board']['hp'],nf)
                    assert c==ref['bills'][k] and [w,d]==ref['law'][k]
                    f=nf
                assert s is None
    finally:p.close()
    save(f'study/rank-{tag}-{source}-{arm}.gz',dict(tag=tag,source=source,arm=arm,counts=out))
    print('tests, edges tickets atoms slow too-large',len(out),[sum(row[k]for row in out) for k in range(2,7)])
if __name__=='__main__':run(*sys.argv[1:])
