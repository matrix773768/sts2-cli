"""Historical RP5 read-out, fixed witnesses, and a small equal-slot challenge."""
from domain6 import *
from rp_assay6 import worker,measure,FIX,DEFAULT,put5,DES,JOB,ProcessPoolExecutor
from rp_source6 import csv5,order,BOSSES,recover
from rp_batch5 import origin
from rp_design5 import spec
from rp_chain import execute,point
from collections import Counter,defaultdict
from statistics import fmean

AUD=JOB/'retention'
PANEL=DES/'retention.json.gz'
HISTORICAL=DES/'old-tables.json.gz'
FIXED=2042055839
CASES=[92,146,369,257,375]
SIZES=[4,16,48]

def historical():
    keep=csv5('growth/retention.csv')
    ctl=csv5('growth/controls.csv')
    misses=csv5('selection/misses.csv')
    reach=csv5('fresh/ranks.csv')
    assert (len(keep),len(ctl),len(misses))==(96,60,125)
    tally=Counter(r['case'] for r in keep)
    contrast=[]
    for r in keep:
        if r['cold'] and r['selected'] and r['first_cold24'] and r['first_chosen24']:
            delta=int(float(r['first_chosen24']))-int(float(r['first_cold24']))
            assert abs(delta-float(r['first_delta24']))<.0001
            contrast.append(dict(name=r['name'],seed=int(r['seed']),arm=r['arm'],case=r['case'],delta=delta,
                win=int(float(r['wins_chosen24']))-int(float(r['wins_cold24']))))
    available=defaultdict(dict)
    for r in ctl:
        available[r['name']][r['arm']]=r
    for r in keep:
        if r['name'] not in available:
            continue
        for key,arm in [('chosen',r['arm']),('cold',r['arm']+'0')]:
            t=available[r['name']][arm]
            if t['first_48'] and r[f'first_{key}48']:
                assert float(t['first_48'])==float(r[f'first_{key}48'])
    witness=next(t for t in reach if t['key']=='f-H-2067541212-00246')
    assert witness['joint_rank']=='28' and witness['nominees']=='["H"]'
    assert [float(available['node-38'][a]['first_48']) for a in ('old','X0','X')]==[27,24,7]
    return dict(retention=tally,contrasts=contrast,controls=available,witness=witness,
        miss_by_arm={a:Counter(t['miss'] for t in misses if t['arm']==a) for a in sorted({r['arm'] for r in misses})},
        inputs={k:sha(FIVE/'results'/k) for k in ('growth/retention.csv','growth/controls.csv','selection/misses.csv','fresh/ranks.csv')})

def lock():
    if not HISTORICAL.exists():
        print(put5(HISTORICAL,historical()),flush=True)
    old=read(HISTORICAL)
    pop=read(open_pin(next(r for r in read(FIFTH/'population/index.json')['parts'] if
                   r['path'].endswith('/2042055839.json.gz'))))
    counts={r['key']:[int(r[k]) for k in 'AQT'] for r in csv5('standard/coverage.csv')}
    five=[]
    for idx in CASES:
        t=next(r for r in pop['rows'] if r['index']==idx)
        ref=spec(t)
        data=origin(ref)
        p=point(data['world'])
        # RP4 inherits rp_cycle3's transcript-bound hash, not the RP2 projection.
        assert ref['seed']==FIXED
        assert sig([FIXED,FIX,data['world']['tape'][:p['step']],p['rp_rng'],p['ov_pre'],p['menu']])==t['entrance']
        five.append(dict(source=ref,before=t['entrance'],known=counts.get(ref['key'])))
    assert [r['known'] for r in five[:3]]==[[4,2,3],[3,3,2],[4,4,2]]
    record=read(FIFTH/'growth/readout.json.gz')['roster']
    groups=read(open_pin(record))['groups']
    eligible=[]
    for name in sorted(old['controls']):
        r=groups[name]
        part=r['arms']['X']
        # Compare two selection rules over the same archive without injecting
        # known outcomes into either nomination or denial. One X direction per world.
        cold=part['cold']
        nominated=part['nominated']
        if cold and len(nominated)==3 and any(t['original']=='Death' and t['key']!=cold['key'] for t in nominated):
            eligible.append(name)
    names=['node-38']+[s for s in order('compare',eligible) if s!='node-38'][:3]
    assert set(names)<=set(eligible)
    test={}
    for name in names:
        r=groups[name]
        part=r['arms']['X']
        old3=part['nominated']
        cold=part['cold']
        failed=next(t for t in old3 if t['original']=='Death' and t['key']!=cold['key'])
        rest=next(t for t in old3 if t['key'] not in (failed['key'],cold['key']))
        test[name]=dict(seed=r['seed'],blind=old3,protect=[cold,failed,rest])
    assert len(set(t['seed'] for t in test.values()))==len(test)
    out=dict(at=now().isoformat(),historical=pin(HISTORICAL),available=eligible,groups=test,
        case=five,roster=record,keys=['case16','case48'],dose=SIZES,rule='equal 3x4 -> 2x16 -> 1x48; blind by wins then first then z12 and z1. protect X0; challenger needs more wins, or equal wins and +3 first. Always keep an original failure nominee. Fixed archive, no new growth.')
    print(names,put5(PANEL,out),flush=True)

def one(args):
    ref,tag,begin,end,mode=args
    gate(400000000)
    dst=AUD/mode/tag/ref['key']
    complete=dst/f'{begin}-{end}.json.gz'
    if complete.exists():
        assert read(complete)['source']==ref
        return pin(complete)
    d=origin(ref)
    results=[]
    for k in range(begin,end):
        ck=dst/f'r{k}.json.gz'
        if not ck.exists():
            gate(300000000)
            if mode=='chain':
                # Only this job owns the raw chain. Incomplete raw receipts are preserved.
                obj=execute(worker('stage2'),ref['ref'],FIX,'rp6/'+tag,k,dst/f'raw-{k}-{time.time_ns()}',data=d)
            else:
                e=BOSSES[int(mode[-1])]
                obj=measure(worker('stage5a'),d,e,k,'rp6/'+tag,DEFAULT)
            put5(ck,obj)
        y=read(ck)
        if mode=='chain':
            assert y['origin']==ref['ref'] and y['index']==k and y['tag']=='rp6/'+tag
            a=y['bouts'][0]['mark']
            b=y['bouts'][1]['mark'] if len(y['bouts'])==2 else None
            z=dict(first=int(a['won']),win=int(y['win']),z1=a['z'],z12=b['z'] if b else 0.,
                hp=a['hp'],end=a['end'],hp_last=b['hp'] if b else None,cpu=y['cpu'],ref=y['ref'])
        else:
            l=y['label']
            assert y['proof']['verified'] and l['k']==k and l['enemy']==BOSSES[int(mode[-1])]
            z=dict(win=int(l['won']),z=l['z'],cpu=l['play_cpu']+l['proof_cpu'])
        results.append(dict(k=k,proof=pin(ck),**z))
    return put5(complete,dict(source=ref,tag=tag,mode=mode,results=results))

def stage(pool,name,sources,n,modes):
    p=AUD/(name+'.json.gz')
    unique={s['key']:s for s in sources}
    if p.exists():
        out=read(p)
        assert out['sources']==unique
        return out['scores']
    tasks=[(r,name,i,min(i+4,n),mode) for i in range(0,n,4) for mode in modes for r in unique.values()]
    records=[]
    score=defaultdict(lambda:defaultdict(list))
    for i,ref in enumerate(pool.map(one,tasks),1):
        records.append(ref)
        t=read(open_pin(ref))
        score[t['source']['key']][t['mode']].extend(t['results'])
        if i%20==0 or i==len(tasks):
            print(name,i,len(tasks),now().isoformat(),flush=True)
    rows={}
    for k,x in score.items():
        rows[k]={}
        for m,v in x.items():
            assert len(v)==n and [q['k'] for q in v]==list(range(n))
            r=dict(n=n,wins=sum(t['win'] for t in v),cpu=sum(t['cpu'] for t in v))
            if m=='chain':
                r.update(first=sum(t['first'] for t in v),z1=fmean(t['z1'] for t in v),z12=fmean(t['z12'] for t in v))
            else:
                r['z']=fmean(t['z'] for t in v)
            rows[k][m]=r
    put5(p,dict(sources=unique,records=records,scores=rows,panel=pin(PANEL)))
    return rows

def cases(pool):
    refs=[t['source'] for t in read(PANEL)['case']]
    for n in (16,48):
        stage(pool,f'case{n}',refs,n,('single0','single1','single2','chain'))

def compare(pool):
    panel=read(PANEL)['groups']
    # Fixed priority, no outcome access. Shrink worlds only, never pool doses.
    allocation=AUD/'size.json'
    if not allocation.exists():
        seconds=(CUTOFF-now()).total_seconds()
        n=4 if seconds>=480 else 3 if seconds>=360 else 2 if seconds>=230 else 1
        priority=['node-38']+order('compare',[s for s in panel if s!='node-38'])
        put5(allocation,dict(seconds=seconds,names=priority[:n],at=now().isoformat()))
    panel={s:panel[s] for s in read(allocation)['names']}
    arms={name+'-'+m:g[m] for name,g in panel.items() for m in ('blind','protect')}
    history=[]
    for n in SIZES:
        scores=stage(pool,f'hold{n}',[r for v in arms.values() for r in v],n,['chain'])
        history.append({k:[dict(key=t['key'],**scores[t['key']]['chain']) for t in v] for k,v in arms.items()})
        def score(t):
            z=scores[t['key']]['chain']
            return (z['wins'],z['first'],z['z12'],z['z1'])
        for k,v in arms.items():
            if n==48:
                assert len(v)==1
            elif k.endswith('blind'):
                arms[k]=sorted(v,key=score,reverse=True)[:2 if n==4 else 1]
            elif n==4:
                arms[k]=[v[0],max(v[1:],key=score)]
            else:
                a,b=map(score,v)
                arms[k]=[v[int(b[0]>a[0] or (b[0]==a[0] and b[1]>=a[1]+3))]]
        seal=AUD/f'select-{n}.json.gz'
        if not seal.exists():
            put5(seal,dict(arms=arms,at=now().isoformat()))
        assert read(seal)['arms']==arms
    print(put5(AUD/'comparison.json.gz',dict(rounds=history)))

if __name__=='__main__':
    if not PANEL.exists():
        lock()
    if sys.argv[1]!='lock':
        with ProcessPoolExecutor(int(sys.argv[2])) as pool:
            {'case':cases,'compare':compare}[sys.argv[1]](pool)
