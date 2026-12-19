"""Pre-outcome allocation. The operator lowered the disk stop to 90 decimal GB."""
from co import *
import order_reference as ref
def main():
    safe();ref.tests()
    def path(k):return Z/('demo' if k.startswith('games') else 'pilot')/k
    def rate(k):
        t=obj(path(k))['times']
        i,a=t[1];j,b=t[-1]
        return (b-a)/(j-i)
    def total(*ks):return sum(obj(path(k))['wall'] for k in ks)
    def size(k):return sum(a.stat().st_size for a in path(k).glob('*.gz'))
    def unit(*ks):return sum(rate(k) for k in ks)
    e=unit('index.json.gz','admitted.json.gz')
    t=total('fit.json','frozen.json')/64
    dnr=unit('trips.json.gz','verified.json.gz')
    cost=unit('arena.json','audit.json.gz')/17
    full=total('games.json','games-full.json.gz')/24
    fixed=(2*(total('index.json.gz','admitted.json.gz')-32*e+
            total('trips.json.gz','verified.json.gz')-64*dnr+
            total('arena.json','audit.json.gz')-408*cost)+22*12+175)
    p=read(Z/'pilot/frozen.json')
    assert p['steps']==32 and p['stats']['roots']>0 and (Z/'smoke.json').is_file()
    fc=size('arena')/408;tc=size('inputs')/32;ds=size('donor')/64
    space=free();elapsed=timing();trials={};choice=None
    for name,x in ref.PLANS.items():
        n,k,steps,h,extra,greedy,j=x
        counts=ref.costs(x);dev=32*ref.cases(counts)/(h*2)
        times=dict(training_entry=e,update_with_recheck=t,donor_start=dnr,two_act_run=full,
              fixed=fixed+dev*cost+256*e+64*dnr)
        disk=dict(training_entry=tc,update_with_recheck=size('model')/64,donor_start=ds,
                  two_act_run=size('games')/24,fixed=1e9+dev*fc+256*tc+64*ds)
        for key0 in set(counts)-times.keys():times[key0]=cost;disk[key0]=fc
        wall=elapsed+1.2*ref.dot(counts,times)+1200
        floor=space-1.2*ref.dot(counts,disk)
        ok=wall<=7200 and floor>90e9
        trials[name]=dict(counts=counts,dev=dev,seconds=times,bytes=disk,estimated_total_seconds=wall,estimated_free=floor,ok=ok)
        print(name,wall,floor,ok)
        if not choice and ok:choice=name
    n,k,steps,h,extra,greedy,j=ref.PLANS[choice]
    lock=dict(tier=choice,n=n,k=k,steps=steps,h=h,extra=list(extra),greedy=greedy,j=j,dev=256,dev_donors=64,dev_h=16,
         training_seed=TRAIN[:k],domain=SALT,when=now().isoformat(),elapsed=elapsed,free=space,stop=90000000000,
         design='SI1 natural W only, balanced blind prefix, 32 roots x <=4; H 1 M .35; F40-32-1, U final affine, AdamW .001/.00003; no selection',
         rule='W R L RL A ALL; H only forced, inclusive 0.5 HP; fixed U reference, fallback and P-A; greedy W/A only',
         main='ALL96-W96; ALL32-W96; per-entry paired seed mean, equal room; PCG64 26121981 ancestor 20000 percentile',
         transfer='first seed W96 ALL96 ALL32',trials=trials,
         sources={p.name:sha(p) for p in D1.glob('*') if p.is_file()},
         pins=[pin(Z/q) for q in ('start.json','build.json','reserve.json.gz','slate.json.gz','pilot/frozen.json',
              'smoke.json','pilot/audit.json.gz','demo/games-full.json.gz','pilot/verified.json.gz')])
    print(put(Z/'lock.json',lock))
if __name__=='__main__':main()
