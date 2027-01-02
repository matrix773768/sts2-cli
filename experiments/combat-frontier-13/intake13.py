"""DATA-2 provenance and eligibility. Only the frozen index is required for assignment."""
from base13 import *
import library2
def access():
    manifest=read(D/'release.json');seal=read(D/'closed.json')
    assert seal['release']==SEAL==digest(D/'release.json')
    assert seal['plan']==manifest['plan']==PLAN==sig(read(D/'plan.json')['contract'])
    for n,h in manifest['code'].items():assert digest(E.with_name(D.name)/n)==h
    for n,h in manifest['control_files'].items():assert digest(D/n)==h
    import seal2
    before=sys.path.copy()
    try:approved,protections=seal2.origins()
    finally:os.chdir(E);sys.path[:]=before
    ref=read(D/'reviews'/manifest['audit'])
    assert protections==ref['protection'] and len(ref['verified']['unresolved'])==35
    return set(approved.values()),sig(protections),set(ref['verified']['unresolved'])
def begin():
    a=guard(80000000)
    assert git('rev-parse','HEAD')==HEAD and git('branch','--show-current')=='research/m1-rep-9d2a'
    for x in (W/'brief/SHA256SUMS').read_text().splitlines():
        h,n=x.split();assert h==digest(W/'brief'/n)
    assert digest(Path.home()/'Downloads/COMBAT-FRONTIER-13.zip')=='51bcc176b064175521c0578de6384d50e637d2dc2a1c93ac4bb273db2b43dc42'
    ok,pin,blocked=access()
    db=library2.Dataset(verify=True)
    assert (len(db.bykey),db.n,len(db.pool))==(256843,1184170,72950)
    cells=defaultdict(Counter);owners=defaultdict(set);shared={}
    counts=Counter()
    for k,(_,item)in db.bykey.items():
        _,entry,o,c,src,n,_=item[0]
        assert o in ok and entry not in blocked and k==sig([PLAN,entry])
        g=group(o);assert shared.setdefault(o,g)==g
        if c not in CELLS:continue
        cells[g+c].update(battles=1,points=n,zero=int(n==0))
        if n:owners[g+c].add(o);owners[g].add(o)
    for s,sub in owners.items():counts[s]=len(sub)
    print(counts,cells,flush=True)
    import torch
    freeze('start',start=a,head_start=git('status','--short'),plan=PLAN,source=SEAL,protected=pin,
        base_code=code('intake13.py','base13.py','job13.py'),roster=sig(shared),members=counts,counts=cells,
        environment=[sys.version,torch.__version__,torch.cuda.is_available(),os.cpu_count(),subprocess.check_output(['nvidia-smi','--query-gpu=name,memory.total','--format=csv']).decode()],
        rule='DATA2 train only. All worlds and derived battles sharing canonical master kept together. Stable f13owner hash buckets 85/5/10. F10-12.1 aliases denied. Macro four hard cells. No D except restricted subsequent distribution check. No report labels until model freeze.',
        random='train hands 13001, tune 13002, internal 13003-6, online 13007, reprice 13.771e15. Independent of hidden future and scores. Paired init 1313 and 1314.',
        storage='AC, RAM 3.5GB, 75/72/70 decimal GB. Historical data read only.')
def index(db):
    tbl=defaultdict(lambda:defaultdict(list))
    for u in db.pool:
        g=group(u)
        for k in db.pool[u]:
            r=db.bykey[k][1][0];c=r[3]
            if c in CELLS:tbl[g,c][u].append((k,r[5]))
    return tbl
def order(t,g,c):
    return sorted(t[g,c],key=lambda u:sig([13040,u,c]))
def pick(sub,u):
    # First sample one combat and one real C, then traverse the rest without replacement.
    import random
    rng=random.Random(sig([13041,u]))
    lines=sorted(sub[u]);rng.shuffle(lines)
    stacks=[[(k,j)for j in rng.sample(range(n),n)]for k,n in lines]
    while stacks:
        for q in stacks:yield q.pop()
        stacks=[q for q in stacks if q]
def select(t,g,n,skip=0):
    import itertools
    for c in CELLS:
        sub=t[g,c];us=order(t,g,c)
        it=[pick(sub,u)for u in us]
        rows=((u,z)for r in itertools.zip_longest(*it)for u,z in zip(us,r)if z is not None)
        yield from ((c,u,k,i)for u,(k,i) in itertools.islice(rows,skip,n+skip))
