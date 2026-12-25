from delta import *
from platform import platform,processor
def stream(tag,i):
    for j in range(100000):
        yield int(sha(f'OPT3/lock1/{tag}/{i}/{j}'.encode())[:14],16)%(2**23)
def design():
    lab=Lab();used=set(range(50000));out={}
    for b in (ONE,L/'combat-optimal-1/run01'):
        if (b/'design.json').exists():
            d=read(b/'design.json')
            for arr in d.values():
                if isinstance(arr,list):used.update(v[0]for v in arr if isinstance(v,list)and isinstance(v[0],int))
    for tag in ('pairs','witness','random','speed','reverse'):
        items=[]
        for i in ([0]if tag=='speed'else [0,1,2,3,4]if tag=='reverse'else [0,1,2,3,4,7]):
            need={rid(g):dict(pairs=64 if i==0 else 5 if i==7 else math.ceil(32/len(roots(i))),witness=1,speed=2)[tag]for g in roots(i)}if tag not in ('random','reverse')else {'*':(12 if i==0 else 5)if tag=='random'else 2}
            for s in stream(tag,i):
                if s in used:continue
                used.add(s);f=lab.start(seed(s,i,0));k=rid(origin(i,0,f));key='*'if '*'in need else k
                if need[key]:
                    items.append([s,i,k,sha(raw(f))]);need[key]-=1
                    if not any(need.values()):break
            assert not any(need.values())
        out[tag]=items;print(tag,len(items),now(),flush=True)
    lab.close();put(K/'design.json',out)
def lock():
    o=read(K/'open.json');m=read(KIT/'LOCK-TEMPLATE.json');assert git('rev-parse','HEAD')==m['parent']
    cfg=read(K/'pilot/v1/cfg.json');assert cfg==read(ONE/'lock.json')['sampling']['configs']
    m['status']='frozen';m['locked']=now();m['cfg']=cfg
    m['fill_before_confirmation']=dict(run_id='run01',revision=m['parent'],source_hashes=source(X),policy_hashes=o['weights'],pilot_costs=source(K/'pilot'),tier='L+; B 3 singles; triples on L+ only',matrix_hash=hashfile(KIT/'matrix.csv'),resource_estimates='16 logical processors. Pilot 44 fights, 406 random replays, D6 + tail. Reserve 18 GB, floor 70 GB. At most 4 concurrent policy workers. Use cells as restart units. Deepest draw or B in separate worker with memory observation.',cluster_counts={0:64,1:7,2:11,3:11,4:16,7:5},lists_and_namespaces=hashfile(K/'design.json'),weights='uniform per encounter across ordered legal roots, 5000 common cluster resamples within strata. Fuzzy DEL_B replication only. All other intervals exploratory.',independent_witnesses='one native witness per full cell and root, fresh index replay, random and reverse samples disjoint',precision='checked 64-bit limbs, 2*360360 times 2520^k per turn, k=0/1/3. Exact Q required. Widen by measured bounds.',review='independent unpruned physical reader plus Fraction graph plus native and aggregate replay',stop_rules='105 A plus B attempts. Three pilots in Fuzzy only after L+. Preserve unresolved bounds if mathematical obstruction.')
    m.update(open=hashfile(K/'open.json'),native=hashfile(native()),seeds='512*master+256*reverse+8*deck+encounter',hardware=[platform(),processor(),os.cpu_count(),33974177792,guard(18e9)],scope=cases(True),names=DECKS)
    put(K/'lock.json',m)
    with (D/'LOCK.json').open('xb')as f:f.write(raw(m))
    print(hashfile(K/'lock.json'),now(),flush=True)
if __name__=='__main__':
    if not (K/'design.json').exists():design()
    lock()
