"""Independent cold check using the historical paired FULL observer, no new selector."""
from source11 import *
from swap_f6 import paired
def audit(group='dev',limit='28'):
    guard()
    h.setup()
    src={r['id']:entry(r) for r in records(group)}
    stats=Counter();proof=[];start=time.monotonic()
    with closing(h.port.Paired())as observer:
        for path in sorted((W/'native/N'/group).glob('*.gz'))[:int(limit)]:
            raw=read(path);row=raw['rows'][0];tape=row['tape'];b=src[raw['id']]
            def frames(t):return observer(**h.pv.hdr(b),actions=t,init=True)
            f=frames(tape)
            assert f[-1]['settled']==row['end']
            assert [e[0] for e in row['trail']]==[u['detail'][i]for u,i in zip(f,tape)]
            assert [e[1]for e in row['trail']]==[u['paid']for u in f[1:]]
            stats['tapes']+=1
            for c in row['cuts']:
                at=c['i']+1
                if not c['d']:continue
                y=f[at]
                assert y['board']==c['d']['board'] and y['detail']==c['d']['menu']
                assert c['c']['phase']=='PlayerTurnStart'
                stats['D']+=1
                paths=c['paths']
                if not paths:continue
                # Verify every accepted stop of the first complete hand per battle;
                # use one stratified path for later hands.
                check=paths if stats['panels']<8 else [paths[len(paths)//2]]
                stats['panels']+=1
                for p,dmg,block,en,hp,binding in check:
                    post=frames(tape[:at]+p);s=post[-1]['board']
                    assert post[-2]['detail'][p[-1]]==binding
                    assert [y['board']['enemies'][0]['hp']-s['enemies'][0]['hp'],s['block'],s['energy'],s['hp']]==[dmg,block,en,hp]
                    stats['paths']+=1
                proof.append([raw['id'],at,len(check),sig(check)])
            if stats['tapes']%8==0:print(stats,flush=True)
    log(H/f'proof_{group}.json',dict(stats=stats,proof=proof,seconds=time.monotonic()-start))
    print(stats)
if __name__=='__main__':audit(*sys.argv[1:])
