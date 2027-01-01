"""Training-only shift diagnostics. Match on room, turn, and current pressure."""
from runtime12 import *
from native12 import Probe
from solve12 import now
def generate(limit='128'):
    guard()
    idx=read(old.H/'index.json')
    files=sorted((W/'natural/train').glob('*.gz'),key=lambda p:sig(['shift',p.stem]))
    roster=[]
    for p in files:
        r=idx[p.stem]
        if r['cell']not in CELLS:continue
        assert r['split']=='train'
        roster.append((r,a.entry(r),read(p)['tape']))
    init(['B12'])
    with closing(connect())as host:
        for i,(r,b,teacher) in enumerate(roster[:int(limit)]):
            dst=W/f"student/{r['id']}.gz"
            if dst.exists():continue
            x=play(host,b,'B12')
            save(dst,dict(r=r,b12=x['world']['tape'],teacher=teacher,seconds=x['wall']))
            if i%20==0:print(i,flush=True);guard(False)
        assert not host.identity()['denied']
def select():
    pairs=[];jobs=[];diagnostic=Counter()
    with closing(Probe()) as pr:
        for p in sorted((W/'student').glob('*')):
            v=read(p)
            if v['teacher']==v['b12']:diagnostic['same']+=1;continue
            k=p.stem;traces=[pr(k,v[key],trace=True)['trail']for key in ('teacher','b12')]
            for a,b in zip(*traces):
                if a['a']!=b['a']:break
            first=a['i']
            opts=[]
            for i in traces[0][first+1:]:
                for j in traces[1][first+1:]:
                    x,y=i['b'],j['b']
                    if x==y or x['choice']or y['choice']or x['turn']!=y['turn']or x['phase']!=y['phase']:continue
                    if abs(now(x)-now(y))>5:continue
                    if i['cuts'] and j['cuts']:continue
                    opts.append((abs(now(x)-now(y)),abs(x['energy']-y['energy']),i['i'],j['i']))
            if not opts:diagnostic['unmatched']+=1;continue
            diff,energy,it,ib=min(opts)
            pair=[k,first,diff,energy]
            for side,at,trace in zip(('teacher','b12'),(it,ib),traces):
                root=sig(['shift',k,side])
                jobs.append(dict(id=k,root=root,donor=v['r']['donor'],cols=4,prefix=v[side][:at],words=[[]]))
                pair.append(dict(key=root,at=at,b=trace[at]['b']))
            pairs.append(pair)
    print(len(pairs),diagnostic,flush=True)
    assert len(pairs)>=32
    save(W/'deviations.gz',pairs)
    save(W/'tasks/shift.json',jobs)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
