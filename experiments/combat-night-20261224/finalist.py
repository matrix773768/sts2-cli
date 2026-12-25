"""One-way registration. No held-out outcome or held-out fight data may be loaded here."""
import rootpanel as r
from nbase import *
import csv
def preregister(exact,near,medium,upper,limit,other,second='-'):
    checktime(9300);guard(15e9)
    lock=T/'root-freeze.json'
    assert not lock.exists()and not (r.ROOT/'late').exists()
    assert not any((T/'fixed'/t).exists() for t in ['f5','f6'])
    u=T/'fixed/f4';f=read(u/'spec.json');assert f['count']==2048
    status=read(u/'verified.json');pr=read(u/'paired/independent.json')
    assert not status['unresolved'] and pr['inputs']==fh(u/'paired/main.json')
    assert f['program']=='n12'
    assert exact in ('N2816m28','N2816m29')and all(s in f['arms']for s in (exact,near,medium,upper))
    dev=read(T/'pool/b2/verified.json')
    assert dev['count']['indexed']==32768
    roles=read(T/'roles.gz');assert r.PROTO['sha_roles']==fh(T/'roles.gz')
    unseen={e[3] for e in roles['late_roots_only']}
    assert len(unseen)==2048
    with (T/'pool/b2/bound-v12/bound-32768.csv').open(encoding='utf-8-sig')as h:
        all_fixed={u0['world_key']for u0 in csv.DictReader(h)}
    fit={q['master']for q in read(T/'student/fit.gz')}
    assert not (fit&all_fixed or unseen & (fit|all_fixed))
    assert len(fit)==7168
    signs={}
    for tag in ('ad1','adh','ladder'):
        p=r.ROOT/tag;d=read(p/'main/second.gz');assert fh(p/'done.gz')==d['proof']
        assert not d['disagreement']and not d['skip']
        signs[tag]=fh(p/'main/second.gz')
    prior=['P','W',exact,near,medium,upper]
    choices=list(dict.fromkeys(prior+[limit]+other.split(',')))
    assert len(choices)==10
    for name in choices:r.policy(name)
    stations=['late','n12','late','7680','12','0',','.join(choices),'base','6']
    assert limit=='N2560m29'
    bridge=['N2048m29','N2304m29']
    assert all(z in choices for z in bridge)
    learned='N256m36b96'
    assert learned in choices and learned in f['arms']
    common=list(dict.fromkeys(prior+bridge+[limit,learned]))
    main=['P',near]
    if second!='-':
        assert second in common and second not in ('P','W',near);main.append(second)
    assert learned not in main
    main.append(learned)
    # No stopping based on any statistic or rollout. Upper panel nominates
    # one primary comparison. All reused records retain their original cost.
    packs={'f5':dict(size=8192,arms=common,cache='f4',reference='W',role='development: matched Width and exact controls'),
           'f6':dict(size=32768,arms=main,cache='f5',reference='P',role='development: primary fixed comparison')}
    m=dict(decision=fh(D/'DECISION.md'),at=now(),budget=BEGIN['deadline'],args=stations,codes=r.codes(),exe=r.binary('n12')['sha256'],
        reading={k:fh(H/k)for k in ['measures.py','mirror.py','rootstats.py','earlycheck.py','panelstats.py','panelcheck.py',
             'pairedmirror.py','nightfixed.py','compactfixed.py','relay.py','diag.py','finalist.py','fixedexact.py']},
        diagnoses='first 1024 consecutive slots and separately all remaining missed, gained or worse/better immediate-win roots',
        diagnosis=fh(H/'late_diag.py'),front=1024,
        choice=dict(fast=exact,primary=near,alternative=medium,price=upper,bridge=bridge,common_budget=learned,boundary=limit,additional=other.split(',')),
        configuration={name:r.policy(name)for name in choices},fixed=packs,
        comparison='trajectory plus boundary type. W alone in denominator. C within 0.5. All common cost ratios use sums, clustered by donor.',
        strict='all W-committed deterministic endpoints in pool, no errors or missing data. Price observed, no interpolation.',
        practical=dict(min_exclusive=.90,max_lost=.01,min_near=.99,missed_win=0,immediate_worse_hp=0,min_reveal=.99,min_match_front=.95,
            min_hp_lo=-.15,min_net_win_lo=-.002,min_item_lo=-.015,min_final_boss_point=-1.,cpu_band=[.90,1.10],
            interpretation='all conjunctive. Need paired evidence vs W on largest common panel. Lower ends of two-sided descriptive 95% cluster intervals on main HP, win and saved potions. No automatic equivalence from same trace, unsupported denominator or close point estimate.'),
        information=dict(fitted=len(fit),held=len(unseen),fixed=len(all_fixed),development=signs,roster=fh(T/'roles.gz'),
                         index=fh(T/'pool/b2/verified.json'),pilot=fh(u/'paired/independent.json'),calibration=fh(D/'LADDER.json')),
        arms_frozen=True,extra_fights=0,natural=0,exclusions='Do not revisit tuning. If a tier cannot finish, preserve completed checkpoints, no outcome-dependent switches.')
    assert put(lock,m)==put(D/'FINAL-LOCK.json',m)
    print(stations,packs,now(),fh(lock))
if __name__=='__main__':preregister(*sys.argv[1:])
