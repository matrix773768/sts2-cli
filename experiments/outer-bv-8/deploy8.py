"""Lock one independent paired roster and preserve outcome-blind time gates through final authentication."""
from bv import *
from produce8 import pinned
import harvest
import math
def lock(seconds):
    pinned()
    from train8 import CFG as learning
    model=U/'models/main/frozen.json'
    f=load(model)
    assert f['cfg']==learning and len(f['nets'])==3 and digest(model)==load(OUT/'trained.json')['frozen']
    assert not (U/'confirm').exists()
    end=34500
    seconds=min(int(seconds),math.floor(end-elapsed()))
    rate=load(OUT/'pilot.json')['costs']['takeover']['plan']
    budget=seconds-180
    n=int(rate*budget/4)//64*64
    allowed=roles()['confirm']
    assert 0<n<=len(allowed)
    ids=allowed[:n]
    # One predesignated block. Reverse a deterministic stratified subset of its complete four-arm assignments.
    block=(n//64//2)*64
    samples=[ids[block+j] for j in [0,9,18,27,36,45,54,63]][::-1]
    z=dict(start=stamp(),elapsed=elapsed(),end=end,seconds=seconds,capacity_rate=rate,tail=180,blocks=n//64,count=n,seeds=ids,
           reverse=samples,model='main',frozen=digest(model),pilot=digest(OUT/'pilot.json'),protocol=digest(OUT/'protocol.json'),
           role=digest(U/'reservation.json'),arm_order=ARMS,reverse_order=ARMS[::-1],
           scores=digest(E/'scoring.py'),handler=digest(E/'deploy8.py'),
           exceptions='Once on a fresh worker for runtime termination. Exclude recurring native failures as unknown. All other deviations stop for inspection.',
           stop='Before any new 64-world block require at least 180 seconds reverse allowance plus the slower of planned 256-run time or 1.15 x recent wall.')
    put(OUT/'confirmation-lock.json',z)
    writecsv(OUT/'roster.csv',[dict(world=i) for i in ids])
    print('locked',n,seconds,stamp(),flush=True)
def pending(lock):
    for i in range(0,lock['count'],64):
        f=U/'blocks/confirm'/f'{i:05d}.gz'
        if f.exists():continue
        recent=[load(U/'blocks/confirm'/f'{j:05d}.gz')['wall'] for j in range(max(0,i-192),i,64)]
        expect=max([256/lock['capacity_rate']]+[x*1.15 for x in recent])
        if elapsed()+expect+lock['tail']>=lock['end']:
            put(U/'admit-stop.json',dict(at=elapsed(),next=i,predicted=expect))
            break
        yield i,harvest.roots('confirm',i,64,'main')
def paired(z):
    # Refresh the whole pool after an I/O fault. Never resample, overwrite a completed tape,
    # or silently downgrade a verification error.
    while True:
        try:
            harvest.batch('confirm',pending(z),8,'main')
            return
        except (OSError,RuntimeError) as exc:
            errors={}
            for path in (U/'incidents').glob('*.json'):
                r=load(path)
                phase,s,k,_=r['args']
                if phase!='confirm':continue
                if 'RUST_BACKTRACE' in r['trace'] or 'proc.stdin.' in r['trace']:
                    errors.setdefault((s,k),[]).append(path.name)
            if not errors or not ('RUST_BACKTRACE' in str(exc) or isinstance(exc,OSError)):raise
            i=next(x for x in range(0,z['count'],64) if not (U/'blocks/confirm'/f'{x:05d}.gz').exists())
            items=harvest.roots('confirm',i,64,'main')
            broken=[q for q in items if len(errors.get(q[1:3],[]))>=2 and not (U/'confirm'/f'{q[1]}-{q[2]}.gz').exists()]
            if broken:
                assert len(broken)<=3 and all(any('RUST_BACKTRACE' in load(U/'incidents'/n)['trace'] for n in errors[q[1:3]]) for q in broken)
                partial=U/'partial-confirm'/f'{i:05d}.json'
                if partial.exists():raise
                put(partial,dict(broken=broken,original=sig(items),time=stamp()))
                harvest.batch('confirm',[(i,[q for q in items if q not in broken])],8,'main')
            else:
                marker=U/'retry-confirm'/f'{i:05d}.json'
                if marker.exists():raise
                put(marker,dict(original=sig(items),time=stamp()))
def execute(reverse=False):
    pinned()
    z=load(OUT/'confirmation-lock.json')
    assert z['frozen']==digest(U/'models/main/frozen.json') and z['protocol']==digest(OUT/'protocol.json')
    assert [int(r['world']) for r in readcsv(OUT/'roster.csv')]==z['seeds']
    with mutex('campaign'):
        if not reverse:paired(z)
        for s in z['reverse']:
            for k in ARMS:assert (U/'confirm'/f'{s}-{k}.gz').exists()
        if not (U/'blocks/reverse/00000.gz').exists():
            harvest.batch('reverse',[(0,harvest.roots('reverse',0,len(z['reverse']),'main'))],8,'main')
        print('end paired',stamp(),flush=True)
def main(mode,*args):
    if mode=='lock':lock(int(args[0]))
    elif mode=='confirm':execute()
    elif mode=='reverse':execute(True)
    else:raise ValueError(mode)
if __name__=='__main__':run(main)
