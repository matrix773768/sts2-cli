"""Sizing from disjoint pilot timings only. Immutable plan, followed by one label-blind cost gate."""
from lab15 import *
from queue15 import *
from spec15 import *
import math
from rp_pool12 import SOURCE
def cold(tag):return JOB/'pred'/(tag+'-cold.json.gz')
def estimates():
    c=fast(done('pilot'))['metrics']
    assert c['total']['battles']==c['scheduled']==984 and not c['total']['unresolved']
    # Bill cold pool launch separately. Bound steady rate by both pools' measured service demands.
    rate=c['scheduled']/max(c['wall']-c['first'],c['native_s']/c['workers'],(c['full_s']+c['secondary_s'])/c['readers'])
    units={}
    for tag in ['PT','PF']:
        a=fast(SOURCE/tag/'manifest.json.gz')
        b=fast(roster(tag));z=fast(directory(tag));v=fast(cold(tag))
        assert [q['ref'] for q in z['items']]==[q['ref'] for q in v['items']]
        assert len(a['items'])==len(b['meta'])==10
        # Includes rejected origins and ineligible windows. Launch/drain overhead also charged below.
        units[tag]=dict(origins=sum(q['wall'] for q in a['items'])/120,restore=sum(q['seconds'] for q in b['meta'])/120,
               infer=sum(q['wall'] for q in z['items'])/10,cold=v['wall']/10,roots=len(z['items'])/10,
               union=sum(sum(q['union']) for q in z['items'])/len(z['items'])/2)
    # 2 origin pools, 2 tree pools, GPU cold starts, I/O, allocation gate and stragglers.
    return dict(native_rate=rate,native_start=c['first']+55,fixed=380,variable=units,extra=1.25,
                per_battle=max(60000,c['allocation']/c['scheduled']*1.4),remaining_bytes=1000000000)
def trial(tier,n,m,battles,est,spent,used,free,initial):
    predict=0.0
    if initial:
        a,b=est['variable'].values()
        predict=est['fixed']+n*sum(x[k] for x in [a,b] for k in ['origins','restore','infer','cold'])
        # Take larger of historical vs pilot T union, and round up F. One matrix replaces a sparse T.
        T=max(7.383,4+a['union']*60/64)
        F=math.ceil(b['union'])
        battles=math.ceil(16*(max(0,math.ceil(a['roots']*n)-m)*T+m*64+math.ceil(b['roots']*n)*F))
    battle_s=est['native_start']+battles/est['native_rate']
    extra_s=est['extra']*(predict+battle_s)
    written=int(est['per_battle']*battles+est['remaining_bytes']+(n*1400000 if initial else 0))
    time_ok=spent+extra_s<=META['production']
    disk_ok=written+used<=META['max_added'] and free>FLOOR+SAFE+EXTERNAL+written
    return dict(tier=tier,slots=n,matrix=m,battles=battles,prepare_s=predict,combat_s=battle_s,
                seconds_with_margin=extra_s,write_budget=written,time_ok=time_ok,disk_ok=disk_ok,ok=time_ok and disk_ok)
def lock():
    assert not any((SOURCE/g).exists() for g in ('T','F'))
    assert not RULE.exists()
    test()
    est=estimates()
    st=dict(spent=elapsed(),used=measure({})[1]['allocated'],free=gate())
    tries=[trial(k,n,m,0,est,**st,initial=True) for k,n,m in TIERS]
    for a in tries:print(a,flush=True)
    choice=next(x for x in tries if x['ok'])
    scripts={f.name:sha(f) for f in HOME.glob('*.py')}
    cfg=dict(choice,partition=sha(PLAN),spec=SPEC,head=HEAD,pilot=pin(done('pilot')),hardware=sha(JOB/'stage8b/backend.json'),
        contract=sha(CONTRACT),policy=sha(POLICY),weights=sha(RES/'weights.csv'),scripts=scripts,
        P2=False,at=now().isoformat(),state=st,estimates=est,tiers=tries,remaining_checks='25 minutes ringfenced')
    emit('profile.json',dict(metrics=fast(done('pilot'))['metrics'],
        panels={g:dict(source=fast(SOURCE/g/'manifest.json.gz')['stats'],recover=fast(roster(g))['wall'],
                    roots=fast(roster(g))['meta'],scores=fast(directory(g)),cold=fast(cold(g))) for g in ['PT','PF']}))
    put5(RULE,cfg)
    emit('preregister.json',read(RULE))
    emit('partition.json.gz',read(PLAN))
    print('locked',choice['tier'],sha(RULE),elapsed(),flush=True)
def exact():
    rule=read(RULE)
    assert not (JOB/'samples/confirm').exists() and not files('confirm').exists()
    for k,v in rule['scripts'].items():assert sha(HERE/k)==v
    assert rule['partition']==sha(PLAN) and rule['weights']==sha(RES/'weights.csv')
    st=dict(spent=elapsed(),used=measure({})[1]['allocated'],free=gate())
    if not DOSE.exists():
        attempts=[]
        for k,n,m in TIERS:
            if n>rule['slots']:continue
            groups=[collect(g,n) for g in ('T','F')]
            for matrix in ([m,4] if m>4 and n==rule['slots'] else [4]):
                panel=arrange(groups,matrix)
                a=trial(k,n,matrix,planned(panel),rule['estimates'],**st,initial=False)
                attempts.append(a)
                print(a,flush=True)
                if a['ok']:break
            if a['ok']:break
        assert a['ok']
        put5(DOSE,dict(a,attempts=attempts,rules=sha(RULE),state=st,at=now().isoformat()))
    pick=read(DOSE)
    panel=arrange([collect(g,pick['slots']) for g in ('T','F')],pick['matrix'])
    assert planned(panel)==pick['battles']
    freeze('confirm',panel,[pin(RULE),pin(DOSE)]+[pin(directory(g)) for g in ('T','F')]+[pin(roster(g)) for g in ('T','F')])
    emit('dose.json',pick)
    emit('questions.json.gz',fast(files('confirm')))
    print('locked',sha(files('confirm')),elapsed(),flush=True)
if __name__=='__main__':
    if sys.argv[1]=='lock':lock()
    else:exact()
