"""Read-only cold examples. No writes, training, random resampling, or menu hints."""
from witness5 import *
from series5 import lock
def inspect():
    z=lock()
    with serve()as p,old.serve('v35p')as tr,ref()as drv:
        for name in ('reveal','cut'):
            q=get(f'demo/{name}.gz')
            r=q['r'];v=battle(p,r,q['k'])
            assert v['B']==q['v']['B'] and old.tape(v)==old.tape(q['v'])
            ss=replay(tr,r,q['k'],v)
            assert all(a[:-1]==b[:-1]for a,b in zip(v['J'],q['v']['J'],strict=True))
            rd=Reader(drv,r)
            if name=='reveal':
                print('fee and witness',rd.inspect(ss[q['at']],q['plans']))
                for row in q['paths']:
                    for j,(s,route)in enumerate(zip(row['states'],row['tape'],strict=True)):
                        args=[*old.cfg(),j,*([1,1,3,3]if j==0 else []),255,*s]
                        z=old.ask(p,r,'live5',args)['T'][0]
                        assert path(z)==route
                        c,d,law=rd.segment(tuple(s),route)
                        nxt=(row['states']+[row['final']])[j+1]
                        assert z[3]==c and tuple(nxt)in law
                    assert won(row['final'])
                    print('conditional',row['tape'],row['paid'])
            else:assert ss[q['at']]==q['state']and v['J'][0][2]==3 and control(v)>q['at']
            print(name,r['enc'],q['at'],control(v),v['B'][0],[(h[4],path(h),h[3])for h in v['T']])
        for i,r in enumerate(group('dev')[:12]):
            b=get(f'pilot/dev/{i}.gz')
            x=battle(p,r,b['k'],levels=0)
            same(b['games']['B'],x)
            assert old.tape(x)==old.tape(get(f'pilot/base/{i}.gz')['v'])
        print('zero budget replay',12)
if __name__=='__main__':inspect()
