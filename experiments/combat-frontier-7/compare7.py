"""Pre-specified secondary paired experiment. Repeated timings and direction measured separately."""
from gap7 import *
REP='0-0-11-0,14-0-8-0,0-1-4-0,0-2-5-0,6-0-8-0'
def pilot():
    trials=compute('pilotPairs','pilotOracle','pilotCost','fastPair')
    assert len(trials)==117
    records=[r for x in trials for r in rows_for(x,8)]
    table('PAIR_PILOT',aggregate(records))
    tableview(trials)
    log(H/'pilotRender.gz',trials)
def start():
    # Pilot cost preselection. A second set of donor-correlated development decisions
    # is reserved for replication, still unrelated to the final reserved donors.
    stamp('RECHECK',dict(arms=REP,oracle='extraOracle, family 13, 80 per word',realization='paired price family 22, ascending and reversed observations within run using rotated stages',
        scope='249 same-menu pairs on additional dev entrances. Ordinary separate from change-enriched. No averaging roots as battle HP.',
        metrics=['Direction accuracy among statistically separated gaps (descriptive 1.96 SE rule)',
                 'Paired regret vs independently sampled P-compat continuation, zero HP for death, tie keeps randomized first',
                 'Real native and roundtrip evaluation time, conditional support only. Compare R0x11 vs R14x8 and both plus same 4 common C prices.',
                 'Same temporal support conditional on the given prefix, excluding restoring it off-line. Both clocks include command transport after request, not physical fight time.',
                 'Only call near-clock within ten percent measured total on relevant subset. Report separate ability and timing.'],
        rationale='Protocol before accessing extraOracle estimates. Seven candidate continuation profiles in pilot. Compare unmodified combo with attack/engine/deadline and conservative sensitivity, and two actual cutoffs.'),
        [H/'extraPairs.json',H/'jobs/pilotCost.json',H/'build/flow1/pin.json'],
        modules=['gap7.py','compare7.py'])
def run():
    import labor7
    assert checkpins('RECHECK')['arms']==REP
    labor7.run('extraCost','flow1','extraPairs','22',REP)
def audit():
    checkpins('RECHECK')
    trials=compute('extraPairs','extraOracle','extraCost')
    assert len(trials)==249
    allout=[];t=[]
    for x in trials:
        o=x['o'];i=o['index'];ref=x['d']
        case=dict(idx=i,id=o['id'],j=o['j'],cell=o['cell'],scope=o['scope'],partial=int(o['partial']),
            order='_'.join(o['tags']),wordA='.'.join(map(str,o['words'][0])),wordB='.'.join(map(str,o['words'][1])),
            sourceChange=int(o['change']),truth=x['truth'],se=x['stderr'],hits=sum(q!=0 for q in ref),
            replica1=st.fmean(ref[::2]),replica2=st.fmean(ref[1::2]),strong_ns=round(x['ref_ns']/len(ref)))
        records=rows_for(x,1000)
        for rec in records:
            k=rec['method']
            case[k]=rec['score'];case[k+'_ns']=round(rec['ns'])
        t.append(case)
        allout.extend(records)
    table('CANDIDATES',t)
    report=[]
    for g in ['ordinary','extra','all']:
        matches=[r for r in allout if g=='all'or r['scope']==g]
        for rec in aggregate(matches):
            print(g,rec['method'],*[round(rec[k],3)if rec[k]!=''else 'NA'for k in ('regret','dir','hit','corr','avgNs')])
            report.append(dict(scope=g,**rec))
    table('PRICE',report)
    log(H/'extraRender.gz',trials)
if __name__=='__main__':dict(pilot=pilot,lock=start,run=run,report=audit)[sys.argv[1]]()
