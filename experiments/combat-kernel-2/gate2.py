"""Qualification, nomination and stopping rule. Re-read each actual decision, never the report tables."""
from host2 import *
def totals(tag):
    p=K/tag;test=read(p/'review.json');s=read(p/'start.json')
    assert not test['unresolved']and test['done']==fh(p/'done.json') and test['read']==fh(HERE/'reader2.py')
    out=defaultdict(Counter)
    for i in range(s['n']):
        rec=read(p/'data'/f'{i}.gz')
        trials=Counter(x[1]for x in rec['trials'])
        for _,a,z,v in rec['trials']:
            out[a]['cpu']+=v['policy_ns']/trials[a]
            out[a]['proposal']+=sum(l['proposer'][0]for l in v['world']['search_log'])/trials[a]
    for a in s['arms']:
        for k,w in out[a].items():assert abs(w-test['stats']['all'][a][k][0])<1
    return out
def qualify():
    for f in ['mechanism.json','edges/audit.json','archived/review.json','instrumentation/review.json','bc/review.json','bh/review.json','reverse/review.json']:assert (K/f).is_file()
    u=totals('roots')
    good=[a for a in ('V','H')if u[a]['proposal']<u['RC']['proposal']]
    arms=['P','RC']+(['V','H']if 'H'in good else good)
    print(u,good,arms)
    assert good
    emit(K/'qualify.json',dict(when=now(),arms=arms,passed=good,ns=u))
    return arms
def lock():
    o=read(K/'open.json');at=ensure(10e9)
    assert o['ac']==subprocess.check_output(['powercfg','/getactivescheme']).decode('utf8','replace')
    assert o['runtime']==nf.runtime('n12') and ancestor('rev-parse','HEAD')==o['base']
    q=read(K/'qualify.json');data=totals('pilot')
    assert q['arms']==read(K/'pilot/start.json')['arms']
    good=[a for a in q['passed']if data[a]['cpu']<data['RC']['cpu']]
    assert good,('no qualifying candidate',data)
    main=min(good,key=lambda a:data[a]['cpu'])
    active=['P','RC','V']+(['H']if 'H'in good else [])
    pilot=read(K/'pilot/review.json')
    assert pilot['n']==64 and not pilot['unresolved']
    back=read(K/'certificates.json');assert len(back['result'])==7
    assert (K/'treecheck.json').is_file()
    assert fh(K/'hold.gz')==o['hold']
    roster=read(K/'hold.gz');reserved,dev=screen();old=read(OLD/'hold.gz')
    historical={v['world_key']for v in old};pn=read(K/'pilot.gz')
    H=read(K/'build/h2/meta.json')
    assert not H['profile']and fh(A/H['binary']['path'])==H['binary']['sha256']
    template=read(KIT/'LOCK-TEMPLATE.json')
    workers=6
    peaks=pilot['stats']['all']
    b=max(peaks[a]['host_peak'][3]for a in active)+max(peaks[a]['native_peak'][3]for a in active)
    costs={}
    for tier,size in template['tiers_per_cell'].items():
        n=8*size;scale=n/64*len(active)/len(q['arms'])
        estimate=pilot['data_bytes']*scale
        costs[tier]=dict(per_arm=n,new_FULL=n*len(active),repeat=1,service_seconds=scale*pilot['seconds'],review_seconds=scale*pilot['audit_seconds'],bytes=estimate,
          workers=workers,peak_per_pair_excluding_verifier=b,room_ok=min(o['remaining'].values())>=size,disk_ok=at['free']>71e9+3*estimate+9e9)
    tier=max((k for k,v in costs.items()if v['disk_ok']and v['room_ok']),key=lambda x:costs[x]['per_arm'])
    n=costs[tier]['per_arm'];rows=roster[:n];donors={r['world_key']for r in rows}
    assert len(rows)==n and not donors&(set(o['exposure']['dev'])|reserved)
    assert sorted(Counter(cell(r)for r in rows).values())==[n//8]*8
    probe=['anchors','vbase','hbase','hbase2','corners','guard1','guard2','fresh','fixtures','edges','endings']
    info={f:fh(K/f)for f in ['open.json','mechanism.json','edges/audit.json','qualify.json','cuts.gz','pilot.gz','hold.gz','certificates.json','treecheck.json','treecheck2.json','prefixes.json']+[a+'/pass.json'for a in probe]+[a+'/review.json' for a in ['roots','archived','instrumentation','pilot','orig2','orig3','orig4','bc','bh','reverse','bc2','bh2','bare16','meter16']]}
    assert all(not list((K/t/'faults').glob('*'))and not list((K/t/'incidents').glob('*'))for t in ['pilot','roots','archived','bare16','meter16'])
    assert all(fh(KIT/k)==v for k,v in o['kits'].items())
    spec=dict(template,status='locked',at=now(),edition=template['version'],version='h2',binary=H['binary'],code=sources(HERE),evidence=info,
      head_dirty_builds_weights_engine_hashes=dict(start=o,build=H,other={k:exe(k)for k in ('legacy','diag2','faults','bridge','reverse')},research=ancestor('status','-sb')),
      frozen_rc_qualification_and_workload_identity=dict(K1=o['anchors'],gates=info,prewarm='each arm fresh plus K1 common warmups. nshare false. no cross-arm result cache'),
      per_arm_flags_and_supported_domains=dict(flags={a:bb.config(a,False)for a in active},V='mode28 planner only, forced choice/full board when needed',H='V + active combat snapshot, reusable driver, native replay for hand >10 or non-whitelist action'),
      dev_and_held_donors_aliases_and_exposure=dict(excluded=o['excluded'],development=o['exposure'],pilot_group_count=len(set(r['world_key']for r in pn)),held=sorted(donors),K1held_seen=len(donors&historical),K1held_entry=len(set(r['entry_key']for r in rows)&{r['entry_key']for r in old}),D1dev_seen=len(donors&dev),available=o['remaining'],alias='6,265 independent world_key low32 bijection confirmed on verified b2'),
      back_development_inputs_and_sentinels=BACK,independent_review_and_visibility_checks='reader2.py FULL cold verify then second independent paired totals and donor resampling. Historical external edge oracle, permutations and hidden changes outside timing.',
      pilot_costs_peaks_disk_and_nomination=dict(pilot=pilot['stats']['all'],n=64,ns=data,eligible=good,at=at,alternatives=costs),
      active_arms_and_single_primary_candidate=dict(main=main,arms=active),
      tier_and_ordered_manifest_hash=dict(tier=tier,ordered=sig(rows),pool=o['hold'],use_first=n,selection='largest all-cell stock with disk and stable pilot, no outcome screening'),
      workers_power_affinity_and_repeats=dict(WindowsAC=at['ac'],scheme=o['ac'],workers=workers,mask=255,threads=1,repeat=1,order='rotate by sha256(K2-order,world_key)+within-donor ordinal, reverse alternating cycles'),
      clocks_inclusions_exclusions_and_p95='K1 policy_ns incl proposal, C, quotes and execution. CPU measured separately from service wall, total and verification. Per-entry averages then matched sums. P95 linear. NumPy PCG64 lexicographic donors, paired totals. RC top decile steps >= linear P90, blocks of 32, within-entry order, equal-donor mean sensitivity.',
      failure_policy_and_recovery='Restart only missing immutable shards with matching inputs. Preserve mismatches, abort confirmation for unresolved/technical gaps. No replacement or renomination.',
      output_and_asset_registration='sts2-assets/experiment-logs/combat-kernel-2/run01 assets.jsonl.gz and closed.json, lightweight repo receipt',
      n=n,arms=','.join(active),workers=workers,stop='one highest tier only, independent audit + closure + local commit, no deployment',
      package_sha256='6e11a027c8e936ae5c7d620d4e45276fda9908ba8cf58f6fcb835449e563cda1')
    assert all(k in spec and spec[k]!=None for k in template)
    h=emit(K/'lock.json',spec);emit(K/'lock.sha',(h+'\n').encode())
    print(now(),main,n,active,costs,len(donors),h)
if __name__=='__main__':
    if sys.argv[1]=='qualify':qualify()
    elif sys.argv[1]=='lock':lock()
    else:raise ValueError(sys.argv[1])
