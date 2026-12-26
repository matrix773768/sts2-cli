"""Second lock. Only D0 legal HP, identity, development evidence and room are visible here."""
from ctx import *
from panel1 import sample
def isolation():
    blocked=set(read(J/'exclude.gz'))
    for rr in read(NIGHT/'roles.gz').values():
        for x in rr:blocked.update(map(int,x[2:]))
    for x in read(R/'docs/combat-deep-1/deep-exclude.gz')['rows']:blocked.update(map(int,x))
    for f in (J/'registry').glob('*.gz'):
        obj=read(f)
        blocked.update(z[0]for z in obj['screen'])
        blocked.update(2048*z['master']+32*a+z['i']for z in obj['clusters']for a in math1.DECK)
    panelkeys={int(r['world_key'])for r in math1.read(M/'panel-split.csv')}
    assert len(panelkeys)==2401 and panelkeys<=blocked
    for x in list(blocked):
        if x in range(2**32):blocked.add(identity(x)['low32'])
    seen=set()
    for group in ('confirm','pilot','diag'):
        for s in pool1(group):
            for k in [s]+[s*2048+a*32+i for a in math1.DECK for i in math1.HP]:
                z=identity(k)
                for h in (k,int(z['master']),z['low32']):
                    assert h not in seen and h not in blocked
                    seen.add(h)
    for x in range(2**21):
        if not 950000<=x<1000000:assert identity(x)['low32']not in seen
    return len(seen)
def plans():
    source=iter(pool1('confirm'));trace=[];plan=[];lab=Lab()
    for i in ORDER:
        left={hp:480//len(math1.HP[i])for hp in math1.HP[i]}
        while any(left.values()):
            s=next(source)
            hp=tuple(origin(i,0,lab.start(seed(s,i,0)))[1:3])
            trace.append([s,i,*hp,int(bool(left[hp]))])
            if left[hp]:
                left[hp]-=1
                plan.append(dict(i=i,hp=list(hp),decks=list(DECK),master=s))
        print('screen',i,len(trace),len(plan),flush=True)
    lab.close()
    assert len(plan)==len({r['master']for r in plan})==1920
    plan.sort(key=lambda r:sha(raw(['math1/order',r['master']])))
    rows=[dict(i=c['i'],hp0=c['hp'][0],hp1=c['hp'][1],master=c['master'],a=a)for c in plan for a in c['decks']]
    return dict(hash=put1('plan.json',plan),csv=csv1('plan.csv',rows),screen=put1('screen.gz',trace),
            seen=len(trace),masters=len(plan),pairs=len(rows),strata=34,selection='D0 HP quota, no cards or outcomes')
def checkdeps():
    ini=initial();assert git('rev-parse','HEAD')==ini['actual_head']
    assert hashfile(M/'dependencies.json')==ini['version_and_binary_hashes']
    deps=read(M/'dependencies.json')
    assert source(HOME)==deps['code']and source(FOUR)==deps['four'] and source(KIT1)==deps['package']
    rt=deps['runtime']
    assert hashfile(native())==rt['parent'] and hashfile(J/'build/v02/roll.exe')==rt['X']
    for k,h in rt['weights'].items():assert hashfile(A/k)==h
    for tag,d in deps['native_and_math'].items():
        file='lab.exe'if tag in ('g1','g3','g4')else'math.exe'
        assert hashfile(J/'build'/tag/file)==d
    assert math1.panel(R,None)==ini['panel_audit_and_splits']['summary']
    assert not (DL/'lock.json').exists()
    assert {p.name for p in (L/'panel-access-1').iterdir()}=={'holds-v2.txt','run01'}
    assert hashfile(access.RECEIPT)==ini['panel_audit_and_splits']['receipt']
    for k,h in read(M/'initial.json')['panel']['access'].items():assert hashfile(L/k)==h
    builds={}
    for tag in ('q1','w4','w8','wg','exact','check','ws','q0'):
        d=M/'build'/tag
        h=read(d/'meta.json')
        exe=d/('math.exe'if tag.startswith('w')else 'roll.exe')
        assert hashfile(exe)==h['binary']and hashfile(d/'code.rs')==h['src']
        for p in (d/'code.rs',d/'meta.json',exe):builds[p.relative_to(M).as_posix()]=hashfile(p)
    return dict(files=newpieces(),builds=builds,m=builds['build/q1/roll.exe'],tag='q1',G6=rt['X'],
        dependencies=ini['version_and_binary_hashes'],search=hashfile(DOC/'SEARCH.json'))
def main():
    assert not (M/'freeze.json').exists()
    code=checkdeps()
    n=isolation()
    print('isolation',n,flush=True)
    target=plans()
    samples={p:sample(p,size)for p,size in [('build',512),('probe',256)]}
    index={r['entry']:r for r in math1.read(M/'panel-split.csv')}
    assert len({index[k]['world_key']for keys in samples.values()for k in keys})==768
    m=read(M/'initial.json')
    pilot=read(M/'high/done.json')
    assert read(M/'read/high/done.json')['diff']==dict(trace=0,budget=0,visits=0,loss=0)
    stamp=now()
    m.update(phase='freeze',at=stamp)
    m['freeze'].update(at=stamp,initial_sha256=hashfile(M/'initial.json'),tier='L+',
        reason=dict(pilot_pairs=140,rate=pilot['rate'],peak=pilot['peak'],projected_two_pass_bytes=192*pilot['size'],
             free=safe1(8e9),ram=ram(),reserve_including_review_zip=8000000000,qa=hashfile(M/'qa/full.gz'),
             criterion='4 groups + Sown and obtain-only, no pilot divergence, under memory and disk thresholds'),
        code_and_cfg=code,controlled_plan=dict(target,alias_count=n),
        work_limits=dict(workers=10,actions=180,cap=2000000,menus=120000,states=650000,old=100000,
          timeout_ns=60000000000,total=1000000000,backoff='G6 live5 unchanged, fallback P charged and flagged',
          rss_review_limit=4000000000,free_ram_floor=3900000000,
          extended='w8 then w4 on width, 65000 state cap, t2 120k then t1 300k/1800k. refusal if incomplete.'),
        chosen_mechanisms=['multi-hit','R+Bloodletting','exhaust+FeelNoPain','top+draw','Sown Bash','Lantern','obtain only'],
        normalization_spec='no relabeling, exact physical frames/action indexes, all decision records except timing fields; zero tolerance',
        observer_diff_rules='all physical HP deltas, branch support/mass at each observed reveal, budget interruptions, visits, outcomes, preserve first divergence',
        real_sampling_plan=dict(hash=put1('samples.json',samples),folder='dev0',scope='main',screen_build=hashfile(M/'dev0/build.gz'),
            rule='fixed room alternation and identity hash, 1 per donor, 512+256 incl refusals; P on union of eligible; first 8 admitted probe for extra fanout'),
        unseen_combo=dict(after_lock=[['BurningPact','FeelNoPainCard','Headbutt','TwinStrike','ShrugItOff'],
              ['TwinStrike','Bloodletting','Headbutt','ShrugItOff']],seeds=[990,1022],per=16,enemies=list(ORDER)),
        arm_order='plan.json index parity GM/MG, reverse index, decks and arms in new processes',
        review_and_retry_rules='all rows cold physical reconstruction + opposite order; first determines threshold; retain interrupted attempts, no replacement, no retuning on opened confirm/probe; only missing shards with identical hashes may resume; stop after L+ review and seal')
    print(put1('freeze.json',m),put1(MD/'LOCK.json',m),now())
if __name__=='__main__':main()
