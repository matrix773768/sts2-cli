"""Independent decoder of the frozen registry, CSV and native proofs. Treat P as immutable bytes."""
from identity1 import reservations
from replay1 import *
from sourceeb import oldindex,ancestry
from pair1 import COLUMNS
def check_bridge(v,rec):
    # H2 records literal actions as menu. G3 provides both literals and compact strings.
    f=rec['frame'];a=v['native']['first']
    assert a['board']==f['board']and a['menu']==f['detail'] and a['deck']==f['deck']
    assert f['full']=='['+', '.join(f['detail'])+']'
def check_table(m,rows,pin):
    assert len(rows)==len(m['rows'])and tuple(rows[0])==COLUMNS
    clusters=defaultdict(list)
    for row,line in zip(m['rows'],rows,strict=True):
        file=OUT/'reference'/(row['slot']+'.gz')
        # Separate gzip / JSON reader and hand-mapped columns.
        data=orjson.loads(gzip.decompress(file.read_bytes()));v=data['result']
        assert data['lock']==pin and data['slot']==row['slot']and data['public']==row['public']
        assert v['ok']and v['arm']=='P'and v['native']['verified']=='FULL'
        vals=[pin,row['slot'],row['public'],'P','FULL',int(v['won']),v['settled'],v['paid'],v['drink'],v['discard'],v['whole'],digest(file)]
        assert list(line.values())==list(map(str,vals))
        for k in ('All',row['room'],row['enc']):clusters[k].append((row['donor'],v))
    expected=get('P-summary.json')
    assert expected['arm']=='P'and set(clusters)==set(expected['groups'])
    for k,items in clusters.items():
        facts=expected['groups'][k]
        n=len(items);wins=sum(v['won']for _,v in items)
        assert n==facts['n']and len({d for d,_ in items})==facts['donors']
        assert facts['wins']==wins and facts['win_rate']==wins/n
        for field,target,scale in [('settled','settled_hp_death0',1),('drink','drinks',1),('discard','discards',1),('whole','mean_ms',10**6)]:
            assert abs(sum(v[field] for _,v in items)/n/scale-facts[target])<1.e-8
        assert max(v['whole']for _,v in items)/10**6==facts['max_ms']
def audit():
    kit();guard()
    assert git('rev-parse','HEAD')==BASE and git('branch','--show-current')==BRANCH
    frozen=get('freeze.json');pin=frozen['manifest']
    reg=get('registry.json');bundle=load_locked(pin);m=bundle[0]
    proof=get('cold.json')
    assert pin==proof['manifest']==digest(native.LOCK)
    for v in (reg['panel1']['code'],frozen['code'],proof['pins']):codes(v)
    assert proof['P']==digest(OUT/'P.csv')and proof['summary']==digest(OUT/'P-summary.json')
    assert oldindex()==get('regression.json')
    assert all(get('extra.json')['sources'][0]['pins'][k]==v for k,v in ancestry().items())
    data=reservations(reg,LOG/'combat-night-20261224/run01/roles.gz')
    result=census(m,reg)
    print('identity',data,'index',result,flush=True)
    assignments=read(OUT.parent/'disposition.json')
    indices={x['index']for x in m['rows']}
    assert assignments['assignments']==[('panel'if i in indices else 'scanned')if i<result['acquired']else 'held'for i in range(2048)]
    assert assignments['manifest']==pin and assignments['registry']==m['registry']
    assert digest(OUT.parent/'disposition.json')==frozen['disposition']
    reserve=read(OUT.parent/'reserved.json')
    assert reserve['worlds']==reg['plan'] and reserve['registry']==m['registry']
    lines=table(OUT/'P.csv')
    check_table(m,lines,pin)
    timings=[];launch=[];read_times=[];roots=0;extra=[]
    for r in sorted(m['rows'],key=lambda x:(x['rank'],x['enc'])):
        guard()
        t=time.perf_counter_ns()
        rec=trusted_entry(bundle,r['slot'])
        read_times.append(time.perf_counter_ns()-t)
        v=read(native.baseline_file(r['slot']))['result']
        check_bridge(v,rec);roots+=1
        if r['rank']==1:
            timings.append(restore(r['slot'],pin))
            t=time.perf_counter_ns()
            frames=request(bundle[-1],rec,v['tape'])
            launch.append(time.perf_counter_ns()-t)
            independent_terminal(v,frames,rec)
            extra.append(dict(slot=r['slot'],public=r['public'],terminal=frame_hash(frames[-1]),trace=sha(raw(v['projection']))))
    assert len(timings)==len(launch)==len(extra)==12 and roots==proof['n']==len(m['rows'])
    writeout('samples.json',dict(entry=timings,replay=launch,read=read_times,checks=extra))
    audit=dict(roster=pin,registry=m['registry'],P=proof['P'],facts=proof['summary'],rows=roots,master=result['distinct'],
        scope='FULL + reverse G3 + H2 root comparison + 12 fresh first frames and 12 fresh terminal runs. Shared native rules.',
        scan=result,identity=data,fresh=len(extra),cold=proof['n'],H2_G3=roots,samples=digest(OUT/'samples.json'),at=now(),
        unequal=0,unresolved=0,pins=codepins())
    writeout('audit.json',audit)
    print('OK',digest(native.REVIEW),roots,'replay',len(extra))
if __name__=='__main__':audit()
