from context25 import *
def pre(scan,plan,full,fights,build):
    h=ensure(8e9);g=read(DL/'open.json')
    p=DL/plan;v=DL/full;s=DL/scan;live=DL/fights
    checks={tag:fh(DL/tag/'verified.json')for tag in (plan,full,fights)}
    sample=read(p/'verified.json');study=read(v/'verified.json')
    params=read(p/'start.json')['param'];size=sample['counts']['roots']
    assert size>=32 and read(live/'start.json')['count']==8
    stats=read(v/'results.json');pair=stats['pairs']['Plan-P']
    n=study['keys']['keys'];mean_k=n/size;sr=read(s/'start.json');assert sr['domain']=='dev'
    ratio=len(read(s/'roots.gz'))/sr.get('entries',sum(len(read(y)['rows'])for y in (s/'parts').glob('*.gz')))
    stages=[]
    def rate(f,count):
        cold=f/'cold_wall.json'
        return [elapsed_store(f)/count,(read(f/'done.json')['seconds']+(read(cold)['seconds']if cold.exists()else 0))/count]
    c_screen=rate(s,sr['entries'])
    c_plan=rate(p,size);c_full=rate(v,n);c_fights=rate(live,8)
    lo=pair['variance_within'];hi=max(0.,pair['variance_means']-lo/mean_k)
    unit=[(256,8,64,1024),(512,16,128,2048),(1024,24,256,4096),(2048,32,512,8192)]
    for label,(r,c,k,b) in zip(('S','M','L','L+'),unit):
        cost=[c_screen[j]*min(g['groups']['eligible'][1],math.ceil(1.4*r/ratio))+c_plan[j]*r+c_full[j]*r*c+c_fights[j]*b for j in range(2)]
        safety=cost[0]*1.5+8e9
        stages.append(dict(tier=label,n=r,conditions=c,ref=k,full_cap=b,logical=r*c*5+k*c,
            bytes=cost[0],reserve=safety,seconds=cost[1],se=math.sqrt((hi+lo/c)/r),
            fit=h['free']>=71e9+safety))
    chosen=next(v for v in stages[::-1]if v['fit'])
    eligible=g['groups']['eligible'][1]
    proposal=dict(at=now(),scan=scan,plan=plan,full=full,battles=fights,health=h,build=build,stages=stages,tiers=chosen,
        pilot_roots=size,pilot_conditions=n,pilot_checks=checks,pilot_perf=sample,pilot_estimate=pair,
        s_per_unit=[c_screen,c_plan,c_full,c_fights],projection_rate=ratio,sample_first=min(eligible,math.ceil(1.4*chosen['n']/ratio)),
        param=params,reference='hash ordered independent subset',role='history-exposed fixed panel, no natural rollouts',
        screening='reverse25.gate; earliest on P; retain misses and unaltered decisions',risk='no noninferiority assertion. zero false guarantees. +0.5 and 97.5% lower >0, no unresolved or net additional deaths for expansion',
        costs='Blind same expansion and slots. Only claim isocost within 5% on DEV. Comparisons conditional on frozen policy.',
        stop='if gate fails 512 fixed diagnostic; otherwise tier cap. no tuning after reveal')
    emit(DL/'prelock.json',proposal)
    print('tiers',stages,'choice',chosen,'screen',proposal['sample_first'])
def lock(tag):
    q=read(DL/'prelock.json');tier=q['tiers'];pool=read(DL/tag/'roots.gz')
    roster=pool[:tier['n']];n=len(roster)
    if n<tier['n']:assert len(read(DL/'eligible.gz'))==sum(len(read(p)['rows'])for p in (DL/tag/'parts').glob('*.gz'))
    refs=sorted(range(n),key=lambda i:sig(['ref25',roster[i]['row']['entry_key']]))[:tier['ref']]
    h=ensure(tier['reserve'])
    out=dict(q,freeze=now(),check=h,inputs=fh(DL/'open.json'),prelock=fh(DL/'prelock.json'),eligible=fh(DL/tag/'roots.gz'),
        roots=sig(roster),n=n,ref=refs,conditions=tier['conditions'],filename=tag+'/roots.gz',
        independent=len(set(r['row']['world_key']for r in roster)),sources=sources(HERE),
        hypothesis=['Plan-P','Plan-Eval'],confidence=.975,seed=20261225,repeat=5000,
        trial='P, W, Eval, Plan, Blind, Ref. Native unknown barriers. Root prefix then P continuation and one protected terminal response on first next-turn observation for planning arms. No carry beyond horizon.',
        limits='sample estimates only for future, no impossible claims. preserve actual P, no exposed suffix teacher, death zero, unresolved not imputed, no tolerance assumed for safety.')
    import protocol25
    out['protocol']=protocol25.describe(out,read(DL/'open.json'),read(DL/'build'/q['build']/'meta.json')['binary'])
    emit(DL/'lock.json',out);print(n,out['independent'],len(refs))
def decision(tag):
    stats=read(DL/tag/'results.json');q=read(DL/'lock.json')
    u=stats['pairs']['Plan-P'];ok=(u['mean'][0]>=.5 and u['lo'][0]>0 and u['mean'][1]<=0 and u['roots']==q['n'])
    emit(DL/'decision.json',dict(lock=fh(DL/'lock.json'),result=fh(DL/tag/'results.json'),gate=ok,
       battles=q['tiers']['full_cap']if ok else 512,at=now()))
    print(ok,u['mean'],u['lo'])
if __name__=='__main__':dict(pre=pre,lock=lock,decision=decision)[sys.argv[1]](*sys.argv[2:])
