"""Further development on donors unused in the first 160, without touching the reserved sets."""
from context25 import *
import roster25 as ro,lesson25 as L,play25 as F,back25 as U
from collections import Counter
def more():
    v=read(DL/'dev.gz')
    assert fh(DL/'dev.gz')==read(DL/'open.json')['groups']['dev'][0]
    seen={r['world_key']for r in v[:160]}
    return [r for r in v if r['world_key']not in seen]
def additional():
    roots=read(DL/'devscan/roots.gz');extra=read(DL/'additional/roots.gz')
    assert not (DL/'lock.json').exists()
    assert set(v['row']['entry_key']for v in extra)<=set(r['entry_key']for r in more())
    assert len(roots)==117 and fh(DL/'additional/roots.gz')==read(DL/'additional/evidence.json')['roster']
    return roots+extra
def collect(workers):
    rows=more()
    f=spec('additional','e3',dict(scope='exclusive dev donors',roster=sig(rows),n=len(rows),code=fh(Path(__file__))))
    launch(f,ro.scan,jobs_for(rows),int(workers),ro.init)
    data=ro.gather(f);roots=[v['root'] for i,v in data if v['root']is not None]
    assert len(data)==len(rows)and all(r['row']==rows[i] for i,v in data if (r:=v['root'])is not None)
    h=emit(f/'roots.gz',roots)
    emit(f/'evidence.json',dict(roster=h,n=len(roots),done=fh(f/'done.json')))
    print(len(rows),len(roots),len(set(r['world_key']for r in rows)),len([i for i in L.eligible(additional())if i>=117]))
def expand(workers):
    ids=[i for i in L.eligible(additional())if i>=117]
    L.go('extended','e3',','.join(map(str,ids)),'0,2,3','0',60000,int(workers))
    f=DL/'extended';emit(f/'roster.json',dict(extra=fh(DL/'additional/roots.gz'),fixed=fh(f/'start.json'),catalog=fh(f/'catalog.json')))
L.courses=F.courses=U.courses=additional
if __name__=='__main__':dict(collect=collect,expand=expand,play=F.cases,solve=U.do)[sys.argv[1]](*sys.argv[2:])
