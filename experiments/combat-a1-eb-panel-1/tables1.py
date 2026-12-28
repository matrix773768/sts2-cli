"""Only aggregates and the explicitly permitted historical regression keys leave the vault."""
from siteeb import *
from statistics import mean,median
import math
def percentile(seq,p):
    return sorted(seq)[max(0,math.ceil(len(seq)*p)-1)]
def avg(xs):return round(mean(xs),6)
def distributions(m):
    prior=panel.old()
    output('REGRESSION.csv',[{k:r[k] for k in ('key','room','enc','cohort','role')}for r in prior])
    counts=defaultdict(Counter);seen=set()
    for i in range(m['donors_scanned']):
        f=read(native.donor_file(i))
        for r in f['blocked']:counts[r['enc']]['held']+=1
        for r in f['rows']:
            e=r['prefix']['enc']
            if (i,e)in seen:counts[e]['repeat']+=1
            else:counts[e]['first']+=1
            seen.add((i,e))
    occupancy=[];hist=[];stats=[]
    for e,(room,code)in STRATA.items():
        v=counts[e];sub=[r for r in m['rows']if r['enc']==e];data=defaultdict(list);ids=set()
        points={k:0 for k in ('hp_plus','potion_plus','relic_state_change')}
        for r in sub:
            z=native.restore(r,m);p=z['prefix'];f=z['frame'];b=f['board'];a=p['public']
            assert len(b['potions'])==len(b['potion_slots'])and all(b['potions'])
            assert b['hp']>=a['hp']and len(b['potions'])>=len(a['potions'])
            points['hp_plus']+=b['hp']>a['hp']
            points['potion_plus']+=len(b['potions'])>len(a['potions'])
            points['relic_state_change']+=b['relics']!=a['relics']
            for name,value in [('hp',b['hp']),('deck',len(f['deck'])),('potions',len(b['potions'])),('floor',p['floor'])]:
                data[name].append(value)
            ids.add(r['donor'])
        assert sum(v.values())==m['reached'][e]
        assert len(sub)==m['quota']==len(ids)
        occupancy.append(dict(room=room,enc=e,historical=sum(r['enc']==e for r in prior),arrived=m['reached'][e],
             held=v['held'],repeated=v['repeat'],eligible_first=v['first'],after_quota=max(0,v['first']-64),
             below_tier=min(v['first'],64)-len(sub),locked=len(sub),short_of_64=64-len(sub),**points))
        t=dict(room=room,enc=e,n=len(sub))
        for k,seq in data.items():
            for n,x in [('min',min(seq)),('p10',percentile(seq,.1)),('p25',percentile(seq,.25)),('median',median(seq)),
                        ('p75',percentile(seq,.75)),('p90',percentile(seq,.9)),('max',max(seq)),('mean',avg(seq))]:
                t[k+'_'+n]=x
            for val,c in sorted(Counter(seq).items()):
                hist.append(dict(room=room,enc=e,field=k,value=val,count=c))
        t.update(hp_at_most_10=sum(q<=10 for q in data['hp']),no_potion=data['potions'].count(0))
        stats.append(t)
    output('ROSTER.csv',occupancy)
    output('CONDITIONS.csv',stats)
    output('DISTRIBUTIONS.csv',hist)
    tiers=[]
    for q in panel.TIERS:
        if q>m['quota']:continue
        rows=[r for r in m['rows']if r['rank']<=q]
        panel.validate(rows,q)
        x,y=({r['index']for r in rows if r['room']==s}for s in panel.ROOMS)
        tiers.append(dict(quota=q,n=len(rows),elite_masters=len(x),boss_masters=len(y),overlap=len(x&y),masters=len(x|y),
            last_required_donor=1+max(r['index']for r in rows),
            other_same_master=sum(r['rank']>q and r['index']in x|y for r in m['rows'])))
    output('TIERS.csv',tiers)
def baseline(m):
    ref=get('P-summary.json')['groups'];arms=defaultdict(list)
    for r in m['rows']:
        v=read(native.baseline_file(r['slot']))['result']
        for k in (r['room'],r['enc'],'All'):arms[k].append(v)
    records=[]
    for k in (*panel.ROOMS,'All',*STRATA):
        a=arms[k];won=[v for v in a if v['won']];z=ref[k]
        assert len(won)==z['wins']and len(a)==z['n']
        ms=[v['whole']/1.e6 for v in a]
        assert abs(sum(ms)/len(a)-z['mean_ms'])<1.e-8
        records.append(dict(group=k,n=len(a),masters=z['donors'],wins=len(won),losses=len(a)-len(won),
            win_pct=round(100*z['win_rate'],6),settled_hp_death0=round(z['settled_hp_death0'],6),
            paid_survivor=avg(v['paid'] for v in won)if won else '',
            drinks=sum(v['drink']for v in a),discards=sum(v['discard']for v in a),
            drink_mean=round(z['drinks'],6),discard_mean=round(z['discards'],6),
            online_mean_ms=avg(ms),online_median_ms=round(median(ms),6),online_p95_ms=round(percentile(ms,.95),6),
            online_max_ms=round(max(ms),6),online_sum_s=round(sum(ms)/1000,6),cpu_mean_ms=avg(v['cpu']/1e6 for v in a),
            proof_mean_ms=avg(v['proof_time']/1e6 for v in a),warm_replay_mean_ms=avg(v['observe_ns']/1e6 for v in a),
            total_actions=sum(v['actions']for v in a),searches=sum(len(v['native']['budget'])for v in a),
            max_steps=max(max(v['native']['budget'],default=0)for v in a)))
    output('BASELINE.csv',records)
def program():
    kit();guard()
    assert git('rev-parse','HEAD')==BASE
    m=get('manifest.json');reg=get('registry.json');a=get('audit.json')
    codes(a['pins'])
    assert a['roster']==digest(native.LOCK)and a['registry']==digest(native.REG)and a['P']==digest(OUT/'P.csv')
    assert a['facts']==digest(OUT/'P-summary.json') and digest(OUT/'samples.json')==a['samples']
    distributions(m);baseline(m)
    batches=sorted(map(read,(OUT.parent/'jobs').glob('*.json')),key=lambda x:x['at'])
    costs=[]
    for r in batches:
        assert not r['active']and r['peak']<=r['limit']and r['free']>100*10**9 and r['ram']>=4*10**9
        costs.append(dict(stage=' '.join(r['args']),start=r['start'],exit=r['result'],wall_s=round(r['elapsed'],3),
            peak_job_bytes=r['peak'],min_free_bytes=r['free'],min_free_ram=r['ram'],active_at_exit=r['active']))
    output('JOBS.csv',costs)
    pilot=get('pilot.json');frames=get('samples.json');cold=get('cold.json')
    times=[v['total_ms']for v in frames['entry']]
    timing=dict(first8_s=pilot['elapsed_ns']/1e9,first8_matches=pilot['replays'],first8_losses=pilot['losses'],
        binds_mean_ms=avg(v['bindings_ms']for v in frames['entry']),record_mean_ms=avg(v/1e6 for v in frames['read']),
        launch_and_prefix_mean_ms=avg(v['process_and_prefix_ms']for v in frames['entry']),
        restore_mean_ms=avg(times),restore_median_ms=median(times),restore_max_ms=max(times),
        fresh_full_mean_ms=avg(v/1e6 for v in frames['replay']),cold_s=cold['elapsed_s'],cold_mean_ms=avg(v/1e6 for v in cold['times_ns']))
    src=reg['panel1']['sources']
    docs=dict(name=NAME,base=BASE,branch=BRANCH,kit_sha256sums=KITPIN,
        kit_zip='9e073b0ec0c1954c85a8f183184a72bd4386d7d563f9b4b3c73cb9bb916cb6f0',version=m['version'],quota=m['quota'],
        start=START,registered=reg['panel1']['registered'],frozen=get('freeze.json')['at'],reviewed=a['at'],
        manifest=a['roster'],registry=a['registry'],P=a['P'],P_summary=a['facts'],audit=digest(native.REVIEW),
        historical=digest(OUT/'regression.json'),tree2=native.T2,nnue5=native.NN5,
        inputs=dict(game=src['version'],character=src['character'],ascension=src['ascension'],mode=src['mode'],
             h2=src['native']['sha256'],g3=src['observer']['sha256'],outer=src['outer'],contract=src['contract'],
             settings=src['config'],assets=src['inputs'],clocks=get('clock.json')['sha']),
        freshness=a['identity'],roster=a['scan'],full=a['rows'],cold=a['cold'],fresh=a['fresh'],
        H2_G3=a['H2_G3'],differences=a['unequal'],unresolved=a['unresolved'],cost=timing)
    emit('PANEL.json',docs)
    print('report',docs['freshness'],timing,flush=True)
if __name__=='__main__':program()
