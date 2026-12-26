from ctx4 import *
def lock():
    refs=[Z4/'open.json',Z4/'roots.gz']
    for v in ('one','local','fast'):
        refs.extend((Z4/'build'/v).glob('*'))
    z=dict(head=BASE4,source=src4(),at=now(),refs={p.relative_to(Z4).as_posix():hashfile(p)for p in refs},
        main='C1 single pass. G term 1 corrected by local per-target kill probability. Never use seed or judges. Fallback cold D2.',
        diagnostic='A and B and full D3,D5 over 10x. Stop after 5. B2 draw-first, C pre-shuffle all, U full uniform 3 with one extra D2 visit budget. CPU interpolation uniform mixture on pilot only.',
        ordinary='All remaining frozen roots in order. D2,B2,C,C1,U on same fast binary. Record unknown RB, compare C1 to D2. No sample expansion or additional deals.')
    print(put4('lock.json',z));put4(D4/'LOCK.json',z)
if __name__=='__main__':lock()
