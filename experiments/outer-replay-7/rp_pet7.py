"""Post-hoc 2x2 diagnostic on all 64 realized Queen victories. No new origin, key or potion."""
from rp_carry7 import *
from rp_petbuild7 import PET
from rp_export7 import write_csv,OUT,put
from rp_inherit7 import bind_end,resources
from statistics import fmean
PET_HOME=HOME/'wuppy'
PLOCK=PET_HOME/'plan.json.gz'
BOTH=('wuppy-only-7','wuppy-and-full-7')
LAB=None

class PetLab(CarryLab):
    arm=None
    def changed(self,req):
        assert self.arm in BOTH and len(req['rp2_draw'])==2
        return dict(req,rp2_draw=req['rp2_draw']+[self.arm])

def petlab():
    global LAB
    if LAB is None:
        LAB=PetLab(JOB/'workers'/f'wuppy-{os.getpid()}-{time.time_ns()}',FIX,True,PET)
        Finalize(None,LAB.close,exitpriority=5)
    return LAB

def compare_pet(x,y,a,b):
    assert (x['actor'],x['key'],x['index'],x['seed'],x['origin'])==(y['actor'],y['key'],y['index'],y['seed'],y['origin'])
    assert x['bouts'][0]==y['bouts'][0] and x['moves']==y['moves']
    v,t=x['bouts'][1],y['bouts'][1]
    assert v['before']==t['before'] and v['mark']['hp']==t['mark']['hp']
    i=v['mark']['step']
    assert t['mark']['step']==i
    assert a['world']['tape'][:i]==b['world']['tape'][:i]
    def pre(w):
        row=next(r for r in w['rows'] if r['step']==i-1)
        return [row[k] for k in ('rp_rng','ov_pre','menu')]
    assert pre(a['world'])==pre(b['world'])
    def restored(items):
        assert [r for r in items if r[0]=='Wuppy']==[['Wuppy',0,True]]
        return [['Wuppy',60,True] if r[0]=='Wuppy' else r for r in items]
    p,q=[next(z['entry'] for z in w['ov_fights'] if z['step']==i) for w in (a['world'],b['world'])]
    expected=dict(p,native_counters=restored(p['native_counters']))
    assert expected==q,[k for k in q if expected.get(k)!=q[k]]
    assert resources(q)==t['entry']
    assert [['Wuppy',60,60] if k=='Wuppy' else [k,h,m] for k,h,m in v['mark']['raw']]==t['mark']['raw']
    assert [r for r in t['mark']['raw'] if r[0]=='Wuppy']==[['Wuppy',60,60]]
    assert b['finish_guard']==verify_finish(b['world'])
    proof=b['proof']
    assert bind_end(b['world'],proof['boundary'],proof['extra'])==proof['stages']
    assert proof['actual']['settlements']==[[r['actions'][-1][0],r['hp']] for r in b['world']['settled']]

def plan():
    lock=fast(LOCK)
    rows=[]
    for c in lock['controls']:
        n=c['source']['index']
        for k in range(lock['chains']):
            t=HOME/'chains'/str(n)/str(k)
            v=fast(t/'natural.json.gz')
            if not v['bouts'][0]['mark']['won']:continue
            assert ['Wuppy',60,True] in v['bouts'][0]['before']['native_counters']
            assert ['Wuppy',0,True] in v['bouts'][1]['before']['native_counters']
            rows.append(dict(case=n,k=k,origin=c['source'],natural=pin(t/'natural.json.gz'),filled=pin(t/'filled.json.gz')))
    assert len(rows)==64
    print(put5(PLOCK,dict(at=now().isoformat(),source=pin(LOCK),backend=pin(JOB/PET/'backend.json'),
        arms=BOTH,rows=rows,reason='post hoc all arrivals. Wuppy was 60 then 0. Restore to 60 before stage 4, native HP or full.')))

def probe(row,create=True):
    n,k=row['case'],row['k']
    result=dict(case=n,k=k)
    t=row['origin']
    if create:
        gate(300000000)
        lab=petlab()
        d=origin(t)
    for arm,baseline in zip(BOTH,('natural','filled'),strict=True):
        folder=PET_HOME/str(n)/str(k)
        path=folder/(arm+'.json.gz')
        if not path.exists():
            assert create
            lab.arm=arm
            item=execute(lab,t['ref'],FIX,TAG,k,folder/(arm+str(time.time_ns())),data=d)
            put5(path,dict(item,arm=arm))
        v=fast(path)
        x=fast(open_pin(row[baseline]))
        assert v['arm']==arm and x['restore']==(baseline=='filled')
        a,b=validate_chain(x),validate_chain(v)
        compare_pet(x,v,a,b)
        result[arm]=v
        result[baseline]=x
    return result

def export():
    rows=[probe(row,False) for row in fast(PLOCK)['rows']]
    put(OUT/'wuppy.json.gz',dict(lock=fast(PLOCK),rows=rows))
    panel=[]
    for row in rows:
        for arm in ('natural','filled',*BOTH):
            v=row[arm]
            bout=v['bouts'][1]
            z=bout['mark']
            panel.append(dict(case=row['case'],k=row['k'],arm=arm,won=int(z['won']),stage=z['stage'],z=z['z'],
                 prior=bout['before']['hp'],opened=z['hp'],end=z['end'],net=bout['entry']['hp']-z['end']))
    write_csv(OUT/'wuppy_pairs.csv',panel)
    table=[]
    for n in IDS+['all']:
        for arm in ('natural','filled',*BOTH):
            g=[t for t in panel if (n=='all' or n==t['case']) and t['arm']==arm]
            table.append(dict(case=n,arm=arm,n=len(g),won=sum(t['won'] for t in g),z=fmean(t['z'] for t in g),
                 net=fmean(t['net'] for t in g),failures=[sum(t['stage']==i for t in g) for i in range(3)]))
    write_csv(OUT/'wuppy.csv',table)
    print(table[:4],table[-4:])

if __name__=='__main__':
    gate(500000000)
    if not PLOCK.exists():plan()
    if sys.argv[1]=='report':export()
    else:
        n,limit=map(int,sys.argv[1:])
        jobs=fast(PLOCK)['rows'][:limit]
        with ProcessPoolExecutor(n) as pool:
            for j,row in enumerate(pool.map(probe,jobs),1):
                if j==1 or j%10==0:print('pet',j,len(jobs),now(),flush=True)
