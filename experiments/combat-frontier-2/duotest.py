"""Historical expansion frozen before reading any held-out multi-actor prices."""
from pairs import *
allpairs=[(7,a)for a in range(28)]+[(8,a)for a in (0,1,2,4,7,10,22)]
hold=[x for x in allpairs if x not in devpairs]
dual_names='D21,M21,D00,D10,D20,D11'
def register():
    assert len(hold)==29
    one=rows(W/'duo1-dev.csv');two=rows(W/'duo2-dev.csv')
    assert len(one)==len(two)==30
    for x,y in zip(one,two):
        assert all(x[k]==y[k]for k in ('i','a','arm','x','y'))
        assert abs(float(x['J'])-float(y['J']))<1e-9
    lock('LOCK-DUAL',dict(dev=devpairs,additional=hold,arms=dual_names,reference='OP4 exact opening values, equal cells and original HP weights, no training. Old records are historical. Also compare P and actual T paired finite worlds separately, without reading held-out multi-world outcomes before this lock.',
        main='D21 versus M21. Same legal current segments and choice after reveals. Only future forecast allocates total scheduled hit equally across the two potential attackers in M instead of assigning each attack to its true source. No change to total when both alive, each target retains its own block. D00 forgets inventory, D10 and D20 drop the bonus draw, D11 restores only one hand.',
        evaluation='13th zero-based turn and later use 3 + 0.9 sum remaining, zero on death of all enemies. Live decisions bind and re-select throughout. Dxy x real future hands, first y branch at P/R. Capped future vulnerability only at renewal. Score all openings to 24 rounds then 40 if necessary. Unfinished mass kept unresolved. Complete 29 new cells primary, Nibbits and Seapunk reported separately, no winner selection. Seek mean gap <=.25 worst <=.75 descriptively, positive contribution in both and dropping best group. Quantify timing and real choices. Not a substitute for locked speed test.',
        schedule='5 starting HP pairs per batch, split on resource failure, no cross-world tables at bench, WARM caches for scoring only. Complete 1 of each first, then all. 2 independent workers initially. Keep unfinished in denominator if review cutoff. Extra results only.',
        count=sum(len(roots(*j))for j in hold)),[W/'duo2.exe',W/'duo2-dev.csv',R/'docs/combat-optimal-4/ROOTS.csv',D/'DEPTH.md',D/'PAIRED.json'])
def slices(i,a):
    full=pairhp(i,a)
    return [full[k:k+5] for k in range(0,len(full),5)]
def batch(i,a,k):
    hp=','.join(slices(i,a)[k])
    for d in (24,40):
        path=namepath(f'dual-{k}-{d}','flow',i,a)
        raw=execute('duo2','flow',i,a,d,13,1,dual_names,path,hp)
        result=readscore(raw,i,a,13)
        assert len(result)==len(hp.split(','))*len(dual_names.split(','))
        if not any(float(r['tail'])for r in result):break
    run=read(path.with_suffix('.run'))
    print(i,a,k,len(result),d,round(run['elapsed'],2),round(run['peak']/1e6),max(float(r['tail'])for r in result),flush=True)
    return result
def queue(n):
    config=read(D/'LOCK-DUAL.json')
    assert config['sha256']['combat-frontier-2/duo2.exe']==digest(W/'duo2.exe')
    order=sorted(hold,key=lambda j:((j[1]in(18,19,22)),j[1],j[0]))+devpairs
    todo=[(i,a,k)for k in range(4)for i,a in order if k<len(slices(i,a))]
    def check(job):
        try:return batch(*job)
        except Exception as issue:
            print(job,'ERROR',str(issue)[:256],flush=True)
            return []
    with ThreadPoolExecutor(n)as pool:r=list(pool.map(check,todo))
    if not all(r):raise RuntimeError('see failures')
    save(W/'dual-roots.csv',itertools.chain.from_iterable(r))
if __name__=='__main__':
    if sys.argv[1]=='register':register()
    else:queue(int(sys.argv[1]))
