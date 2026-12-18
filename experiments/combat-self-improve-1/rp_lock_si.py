"""SI1 admission. Sequential metering, no overlap credit. All fits recomputed before each generation."""
from si import *
import si1_budget as envelope
def jobs():
    return [read(p) for p in sorted((Z/'tasks').glob('*/jobs/*.json'))]
def rate(y,rep=1):
    (i,a),(j,b)=y['times'][1],y['times'][-1]
    return max((b-a)/(j-i), (b-y['times'][0][1])/j)/rep
def measure():
    log=jobs()
    def elapsed(cmd):
        t=next(v for v in reversed(log) if [v['module'],*v['args']]==cmd.split() and not v['exit'])
        return t['stop']-t['start']+6
    u=Z/'pilot';x=path('pilot',1);y=path('pilot',2)
    single=read(x/'played.json');cold=read(x/'certified.json')
    pair=read(y/'played.json');back=read(y/'certified.json')
    pre=read(u/'preflight.json')
    cfg=read(y/'learning.json');grad=read(y/'gradient-extra.json')
    roll=read(u/'arena.json');review=obj(u/'audit.json.gz')
    donor=obj(u/'trips.json.gz');audit=obj(u/'verified.json.gz')
    whole=obj(Z/'demo/trips.json.gz');check=obj(Z/'demo/verified.json.gz')
    assert len(check['rows'])==16 and all('bundle' in z for z in check['rows'])
    assert all(not r['issues'] for r in review['rows'])
    assert len(grad['rebuilt'])==2 and read(x/'gradient-extra.json')['source']==pin(x/'learn.json')
    # Initial acquisition, per unit input reconstruction on both independent passes.
    encoder=sum(cfg['prep'].values())/256
    play=max(rate(single),rate(pair,2));proof=max(rate(cold),rate(back,2))
    t=done('pilot',2);blocks=[load(z) for z in t['blocks']]
    block=sum(z['wall'] for z in blocks)/2+sum(z['seconds'] for z in grad['metrics'])/2
    arena=rate(roll,4)+rate(review,4)
    a=rate(donor)+rate(audit);b=rate(whole,3)+rate(check,3)
    rates=dict(physical_train_fights=play+proof+2*encoder,physical_256_blocks=block,dev_fights=arena,confirm_fights=arena,
               dev_donors=a,confirm_donors=a,whole_runs=b)
    by=lambda r:sum(t.stat().st_size for t in r.rglob('*') if t.is_file())
    bytes1=(by(y)-by(y/'models')+sum(v['bytes'] for v in grad['rebuilt'].values()))/256+4096
    holds=by(y/'models')/2+350000
    test=(roll['size']+(u/'audit.json.gz').stat().st_size)/roll['n']+1500
    b0=donor['size']/donor['n']+5400
    space=dict(physical_train_fights=bytes1,physical_256_blocks=holds,dev_fights=test,confirm_fights=test,
               dev_donors=b0,confirm_donors=b0,whole_runs=whole['size']/(3*whole['n'])+4000)
    def both(x,y):
        return elapsed(x)+elapsed(y)
    gen=both('rp_play_si pilot 1','rp_cert_si pilot 1')-(rate(single)+rate(cold))*128
    gen+=both('rp_fit_si pilot 2','rp_gradient_si pilot 2 check')-block*2
    assess=both('rp_arena_si pilot','rp_review_si pilot')-arena*roll['n']
    issue=both('rp_trip_si pilot','rp_review_si pilot trips')-a*donor['n']
    allrun=both('rp_trip_si demo','rp_review_si demo trips')-b*3*whole['n']
    repeat=elapsed('rp_arena_si pilot reverse')
    peak=max(read(Z/'start.json')['free']-v['free_bytes'] for row in log for v in row['samples'])
    return dict(seconds=rates,bytes=space,play=play,proof=proof,encoder=encoder,root=rate(pre)+
        (pre['total']-pre['wall'])/128,job_plus_s=6,peak=peak,gen=gen+assess,assess=assess,donors=issue,
        whole=allrun,reverse=repeat,dispatch_timing='whole supervised job plus outer dispatch, measured pool ramps retained')
def price(row,meters,completed=0,initial=True,observed=None):
    r=dict(row);n=r['n'];k=r['seeds'];g=r['g']
    m=meters
    if completed:
        r['physical_train_fights']-=n*(1+(completed-1)*(1+k))
        r['physical_256_blocks']-=(2*completed-1)*k*n//1280
        r['dev_fights']-=2*r['dev_per_room']*(1+k*(2*completed-1))
    if not initial:r['dev_donors']=0
    ramp=(m['root']*n*g+100+m['donors']) if initial else 0
    # fixed reserves include dispatch, census, in-flight overlap, light reports and terminal audits.
    fg=(g-completed)*m['gen']+ramp
    tail=m['assess']+m['whole']+m['reverse']+m['donors']+300
    secs=dict(m['seconds'],fixed=fg+tail)
    space=dict(m['bytes'],fixed=max(m['peak'],330000000)+140000000)
    if observed:
        for key in ('physical_train_fights','physical_256_blocks','dev_fights'):
            secs[key]=max(secs[key],observed['seconds'][key])
            space[key]=max(space[key],observed['bytes'][key])
        secs['confirm_fights']=max(secs['confirm_fights'],secs['dev_fights'])
    p=dict(elapsed_seconds=timing(),seal_seconds=1800,free_bytes=free(),seconds=secs,bytes=space)
    screen=envelope.forecast(r,p)
    generation=fg+sum(r[j]*secs[j] for j in envelope.KEYS[:3]+['dev_donors'])
    total=sum(r[j]*secs[j] for j in envelope.KEYS)+fg+tail
    reserve=sum(r[j]*space[j] for j in envelope.KEYS)+space['fixed']
    assert round(1.2*reserve)==screen['bytes_with_margin']
    assert abs(1.2*total+1800-screen['wall_with_margin_s'])<.051
    elapsed=p['elapsed_seconds']
    fit=bool(screen['fits_time_space'] and 1.2*generation+elapsed<30600 and 1.2*total+elapsed<34200)
    return dict(plan=r['plan'],done=completed,pilot=p,forecast=screen,generation_s=generation,remaining_s=total,
        end=(now()+timedelta(seconds=total+1800)).isoformat(),left_gb=(p['free_bytes']-1.2*reserve)/1e9,fit=fit)
def observe(g):
    seq=jobs();src=plan();n=src['n'];k=src['seeds']
    examples=0;gen_s=0;block_s=0;fights=0;arena_s=0;store=0;models=0;test=0;ns=0
    def amount(p):return sum(x.stat().st_size for x in p.rglob('*') if x.is_file())
    for j in range(1,g+1):
        p=path('main',j);v=path('dev',j);z=read(p/'played.json');a=read(p/'certified.json')
        examples+=z['n'];gen_s+=z['wall']+a['wall']-z['times'][0][1]-a['times'][0][1]+2*sum(read(p/'learning.json')['prep'].values())
        data=done('main',j);ns+=len(data['blocks'])
        block_s+=sum(load(r)['wall'] for r in data['blocks'])+sum(r['seconds'] for r in read(p/'gradient.json')['metrics'])
        arena=read(v/'arena.json');audit=obj(v/'audit.json.gz');fights+=arena['n']
        arena_s+=arena['wall']+audit['wall']-arena['times'][0][1]-audit['times'][0][1]
        store+=z['size']+2*amount(p/'inputs')+sum(b['bytes'] for b in a['proof'].values())
        models+=amount(p/'models');test+=arena['size']
    return dict(seconds=dict(physical_train_fights=gen_s/examples,physical_256_blocks=block_s/ns,dev_fights=arena_s/fights),
        bytes=dict(physical_train_fights=store/examples+4096,physical_256_blocks=models/ns,dev_fights=test/fights+1500))
def guard(g):
    safe();v=read(Z/'lock.json')
    for k,h in v['code'].items():assert sha(D1/k)==h,k
    prior=observe(g-1) if g>1 else None
    data=price(v['tier'],v['meters'],g-1,False,prior)
    data.update(measured=prior,clock=now().isoformat())
    res=put(path('main',g)/'admission'/f'{time.time_ns()}.json',data)
    print('G',g,data['fit'],data['end'],data['left_gb'],res,flush=True)
    assert data['fit']
def lock():
    safe();envelope.check()
    assert not (Z/'lock.json').exists()
    m=measure();options=[];tier=None
    print(m,flush=True)
    for row in envelope.PLANS:
        t=envelope.counts(row);r=price(t,m);options.append(r)
        if r['fit'] and not tier:tier=t
        print(r['plan'],r['fit'],round(r['generation_s']),round(r['remaining_s']),round(r['left_gb'],2),flush=True)
    assert tier
    cfg=dict(tier=tier,meters=m,options=options,lock_time=now().isoformat(),origin=pin(Z/'start.json'),salt=SALT,
       code={p.name:sha(p) for p in sorted(D1.glob('*.py'))},plan=pin(Z/'frame.json.gz'),ids=pin(Z/'ids.json.gz'),
       tests=pin(Z/'tested.json'),seeds=TRAIN[:tier['seeds']],weights=WEIGHT,design=sha(SPEC),
       batch=160,by_source=[40,20,20],lr=.00005,decay=.01,clip=10,initial='AdamW once',refresh=256,bootstrap=.3,
       comparison='last S - F, all paired seeds per root then room-balanced HP, loss=0, unrestricted healing',
       strata=['room','encounter','entry hp/max <= .25, <= .5, <= .75, higher','W offered block/exhaust'],
       midpoint=tier['g']//2,dev='repeated natural panel',transfer='W and first-seed F,S',B=20000,paired='PCG64',
       intervals='numeric seed ascending, sample original ancestors across rooms, recompute denominators, 2.5/97.5',
       rng=[26121991,26121992],technical='original key only; no imputation, no replacement, only FULL for batches')
    print(put(Z/'lock.json',cfg))
    rp_table12.RES=L;emit('lock.json',cfg)
if __name__=='__main__':
    if len(sys.argv)>1:guard(int(sys.argv[1]))
    else:lock()
