"""On the original development world only, swap the *rest* of the policy after
the first different commitment. Pair effects conditional on this affected cohort.
All four cells are unilateral runs. A shared prefix is an offline diagnostic."""
from hub7 import *
from pairs7 import load
from play7 import version,launch,run1
import truth7
def design():
    assert len(read('MARGINAL'))==len(load('combatPairs'))==114
    stamp('CROSSOVER',dict(reference='Development hard fights, same original world, all 114 first changed commitments. After either locked word finish with Fast or Plan.',
        reason='Separate an improvement from the initial decision from a difference in later adjustments. Do not pool with resampled estimates or count isolated prices as combats.',
        order='first bit for initial word, second for later strategy. 0 Fast, 1 Plan. Replay with untouched native core.'),
        extra=[H/'combatPairs.json',D/'MARGINAL.csv',H/'jobs/checkmarginal.json'],
        modules=['crossover7.py','delivery7.py'])
def run():
    checkpins('CROSSOVER')
    cases=load('combatPairs');modes=['Fast','Plan'];cfgs=list(map(version,modes))
    guard(True);pulse('crossover',True)
    with closing(launch('cold7'))as e:
        for o,r,b in cases:
            for lead in range(2):
                force=dict(audit_force=o['prefix']+o['words'][lead])
                for tail in range(2):
                    path=W/'crossover'/str(2*lead+tail)/(r['id']+'.gz')
                    run1(e,r,b,modes[tail],cfgs[tail],path,force)
            if not o['index']%10:print(o['index'],r['id'],flush=True)
            pulse('crossover')
        log(H/'jobs/exchange7.json',dict(time=pulse('exchanged'),identity=e.identity(),arms=cfgs))
def test():
    setup();guard(True)
    results=[];totals=Counter();start=tick()
    with closing(pv.Verify())as p:
        for o,r,b in load('combatPairs'):
            i=o['index'];name=r['id']
            entry7=entry(r,p.probe);assert entry7['prefix']==b
            old=[get(W/l/m/(name+'.gz'))for l,m in [('size0','Pack_384_control_U_0_0_6'),('mix0','G_full_mix_2_3_0')]]
            hp=[];counts=[];seen={};bills=[]
            for part in range(4):
                lead,tail=divmod(part,2)
                z=get(W/'crossover'/str(part)/(name+'.gz'))
                assert z['case']==r and z['b']==b and z['mode']==['Fast','Plan'][tail]
                assert z['cfg']==old[tail]['cfg']
                a,h,won,end=truth7.lens(z)
                required=o['prefix']+o['words'][lead]
                assert z['offline']=={'audit_force':required}and a[:len(required)]==required
                changes=z['result']['world']['search_log']
                if lead==tail:
                    assert (a,h,won,end)==truth7.lens(old[lead])
                    original=[l for l in old[lead]['result']['world']['search_log']if l['step']>=len(required)]
                    assert truth7.stable(original)==truth7.stable(changes)
                key=tuple(a)
                if key not in seen:
                    check=truth7.cold(p,entry7,b,z);seen[key]=check
                    log(W/'checkExchange'/str(part)/(name+'.gz'),check)
                    totals['unique']+=1
                u=seen[key]
                totals.update(truth7.validate_native(z,u))
                hp.append(h);counts.append(len(changes));bills.append(u['native']['drink'])
            a,b1,c,d=hp
            results.append(dict(id=name,cell=r['cell'],donor=r['donor'],j=o['j'],FF=a,FP=b1,PF=c,PP=d,
                initIfF=c-a,initIfP=d-b1,restAfterF=b1-a,restAfterP=d-c,interaction=d-b1-c+a,realized=d-a,
                symmetricInitial=(c-a+d-b1)/2,symmetricLater=(b1-a+d-c)/2,
                decisions='.'.join(map(str,counts)),potions='.'.join(map(str,bills))))
            if i%10==0:print(i,name,len(seen),flush=True)
            pulse('exchangedCold')
    log(H/'jobs/reviewExchange.json',dict(time=pulse('exchangeProof'),stats=totals,n=len(results)*4,elapsed=tick()-start))
    table('FOUR_WAYS',results)
    for tag in ('all','1Elite','1Boss','2Elite','2Boss'):
        items=[q for q in results if tag=='all'or q['cell']==tag]
        print(tag,len(items),*[sum(r[k]for r in items)for k in ('realized','initIfF','initIfP','symmetricInitial','symmetricLater')])
if __name__=='__main__':dict(design=design,run=run,test=test)[sys.argv[1]]()
