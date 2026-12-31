"""Predeclared order and modes. No algorithm changes between cold and resident tests."""
from host_f6 import *
MODES=dict(C={},A=dict(mode=1),N=dict(mode=2),L=dict(mode=2,late=False),W=dict(limit=768))
def plan():
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R).decode().strip()==BASE
    assert not any((W/i).exists()for i in ('test','cold'))
    pool=fresh()
    picked=[];extra=[]
    for cell in CELLS:
        choices=[x for x in pool if x['cell']==cell]
        hard=cell[1:]in ('Elite','Boss')
        picked.extend(choices[:4])
        if hard:extra.extend(choices[4:12])
    assert len(picked)==31 and len(extra)==24
    cases=picked+extra
    assert set(c['cell']for c in cases)==set(CELLS)
    names=sorted(p.name for p in (W/'before/C').glob('*.gz'))
    assert len(names)==32
    for p in names:assert get(W/'proofBefore/C'/p)['native']['proof']['binding']['status']=='verified'
    pilot={}
    for a in 'CANWX':
        rows=[get(p)for p in sorted((W/'cal'/a).glob('*.gz'))]
        assert len(rows)==14
        pilot[a]=dict(wall=sum(z['result']['wall']for z in rows),hp=sum(z['result']['world']['settled'][0]['hp']for z in rows),params=rows[0]['cfg'])
    assert abs(pilot['X']['wall']-pilot['N']['wall'])<abs(pilot['W']['wall']-pilot['N']['wall'])
    groups=['test','cold']
    for n in ('beta','cold1'):
        tag=HOST/('build'if n=='beta'else 'clean')/n
        assert get(tag/'pin.json')['sha']==digest(tag/'f5.exe')
        assert get(tag/'input.json')['inputs']==get(HOST/'build/beta/input.json')['inputs']
    pack('locked',cases)
    order={}
    for g in groups:
        seq=[]
        for i,(r,b)in enumerate(load_cases('locked')):
            keys=list(MODES)
            n=i%5
            keys=keys[n:]+keys[:n]
            seq.append([r['id'],keys if g=='test'else keys[::-1]])
        order[g]=seq if g=='test'else seq[::-1]
    lock('FROZEN',dict(ids=cases,first=len(picked),available=Counter(r['cell']for r in pool),donors=len({r['donor']for r in cases}),
        rule='TREE8 historical DEV h+e. Exclude donors of all F5 t, paired h and 4 diagnostic e. Sort by F6-protocol1 ID digest each cell. 4 per cell plus next 8 per hard. Only 3 Act II Elite. Keep empty slots. No replacement.',
        version='beta. C P-compat, A reduced menu common valuation, N frontier, L same without C terminal overwrite, W conventional 768 cap. Separate TREE10 actual path.',
        modes=MODES,order=order,defaults=policy.BASE,pilot=pilot,
        calibration='Development nearest total 512 vs 768, X=768. Test sum resident ratio both passes and maxima, >20 flags. If wall diverges >20% add timing-only predeclared ladder 384/1536 without changing primary.',
        inference='Hard primary, ordinary stability. Settlement HP, wins, saves, losses, drink and discard, worst. Joint resample donors 10000 times seed 683721. No inference of general dominance from historical development.',
        reproducibility='Full root trace on physical commitments, all cold-pass controls must match. Three independent native FULL and G3 per distinct scored trajectory, recheck bindings in each pass. Reversible 32 after cold.',
        local='290 fixed roots incl 269 multi. O=actual plus channel-eligible, price up to first 4 + all intersecting. N=competing final shortlist. J restricted. Public rank6 to end. 8 train and disjoint 16 test. Extra diagnostic arms excluded.',
        restrictions='Historical only. No training or tuning on remaining. No default switch or upload. No unconditional guarantee on sampled threats.'),
        [HOST/q for q in ('locked.gz','compat.gz','pilot.gz','dev.gz','build/beta/pin.json','clean/cold1/pin.json')]+
        [D/'LOSS.csv',D/'MENUS.csv',D/'U.csv',D/'SWAPS.csv',FD/'CLOSED.json',LIB/'deps.json',W/'inputs.json'])
    print(len(cases),len({x['donor']for x in cases}),Counter(r['cell']for r in cases),digest(D/'FROZEN.json'))
def play(name):
    lockfile=get(D/'FROZEN.json')
    for k,h in lockfile['files'].items():assert digest(R.parent/k)==h,k
    plan=lockfile['plan'];order=plan['order'][name]
    assert plan['modes']==MODES and policy.BASE==plan['defaults']
    tag='cold1'if name=='cold'else'beta'
    items={r['id']:(r,b)for r,b in load_cases('locked')}
    warm=load_cases('pilot')[0]
    back=load_cases('compat')
    with closing(Engine(tag))as e:
        for arm,cfg in MODES.items():do(e,*warm,arm,cfg,W/name/'warm'/(arm+'.gz'))
        for i,(id,arms)in enumerate(order):
            r,b=items[id]
            out=[]
            for arm in arms:
                out.append(do(e,r,b,arm,MODES[arm],W/name/arm/(id+'.gz')))
            print(i,id,arms,[s[0]for s in out],flush=True)
        if name=='cold':
            for r,b in back:do(e,r,b,'R',{},W/'reset/R'/(r['id']+'.gz'))
        record(HOST/(name+'.json'),dict(order=order,identity=e.identity(),finish=now()))
if __name__=='__main__':
    if sys.argv[1]=='lock':plan()
    else:play(sys.argv[1])
