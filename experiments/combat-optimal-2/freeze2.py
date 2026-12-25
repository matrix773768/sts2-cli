from delta import *
from platform import platform,processor
def stream(tag,i):
    for j in range(200000):
        yield int(sha(f'OPT2/v1/{tag}/{i}/{j}'.encode())[:12],16)%((2**32-104)//104)
def freeze():
    o=read(K/'open.json');assert git('rev-parse','HEAD')==o['commit']
    cfg=read(K/'pilot/q1/cfg.json')
    lab=Lab();seen=set(range(1000));out={}
    for tag in ('pairs','witness','random','speed'):
        items=[]
        for i in range(8):
            num=128 if i in (0,7)else 32
            need={rid(g):math.ceil(num/len(roots(i)))if tag=='pairs' else 1 for g in roots(i)}
            if tag=='speed':need={'*':2}
            if tag=='random':need={'*':12 if i==0 else 5}
            for s in stream(tag,i):
                if s in seen:continue
                seen.add(s)
                f=lab.start(seed(s,i,0));g=origin(i,0,f);k=rid(g)
                q='*'if '*'in need else k
                if need[q]:
                    items.append([s,i,k,sha(raw(f))]);need[q]-=1
                    if not any(need.values()):break
            assert not any(need.values())
        print(tag,len(items),now(),flush=True);out[tag]=items
    lab.close();put(K/'design.json',out)
    m=read(KIT/'LOCK-TEMPLATE.json');m.update(status='FROZEN-r1',frozen=now(),design=hashfile(K/'design.json'))
    m['run'].update(commit=o['commit'],engine='h2 V0_113_0 isolated precombat adapter v1',assets=hashfile(K/'open.json'),binary_hashes={j:read(K/f'build/{j}/meta.json')['binary']for j in ('v1','k1','k2')},hardware=[platform(),processor(),os.cpu_count(),33974177792,guard(10e9)],time_local=o['start'],source=source(X))
    m['contract'].update(baseline_hp=64,probabilities='uniform rule sampling, conditional public state only; ordered distinct HP; no game encounter mixture')
    m['A'].update(real_cards=dict(zip(m['A']['real_cards'],DECKS[7:],strict=True)),matrix=cases())
    m['B'].update(ordinary_encounters=[IDS[7]],selection_reasons=o['B'])
    m['proof'].update(reference='physical ID combinations and primitive routes, no dominance in second reader',state='i hp[2] vulnerable[2] phase strength debuff shield[2] removed,bags,depth,observed hand energy block',numeric='checked u64 limbs; H=27720 lcm through 12, 2H per turn, H extra only for draw cards; 512 bits or 1024 when deeper',independent_check='all reachable witness branches by Fraction + independent unpruned lower',native_validation='one held-out seed per legal entrance and deck, fresh replay plus random trajectories, targeted mechanism tests',depth_plan='1..common closure per cell; widen by measured depth and precision if necessary; first common comparison at 6 or earlier plus D6')
    m['sampling'].update(configs=cfg,weights=o['weights'],pairing='same native master floor(seed/104); native deck and shuffle unchanged after legal edit, public entry equality, D0 shared per cluster',per_layer_n='ceil(128/N) Fuzzy and B, ceil(32/N) rest, N public roots',seeds='design.json fixed SHA256 streams',uncertainty='5000 paired bootstrap replicates by stratum, no reselection',formal_contrast_or_exploratory='exploratory only, no formal multiple contrast')
    m['pilot'].update(costs={p.relative_to(K).as_posix():hashfile(p)for p in (K/'pilot').glob('**/*.json')if not 'q1'in p.parts},memory_limits='32GiB machine, 10GB disk forecast, 70GB floor, disjoint workers',shards='per cell for proofs, per common seed for rollouts, 4 workers max for P/W, serial timing',tier='L+ requested. All measured pilots closed incl B D14 and Spinner Shrug D16. No performance downgrading.',stop_evidence='all 72 complete plus 1 B or documented residuals')
    val=raw(m);put(K/'lock.json',val)
    with (D/'LOCK.json').open('xb')as f:f.write(val)
    print(sha(val),flush=True)
if __name__=='__main__':freeze()
