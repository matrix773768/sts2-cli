from cm2 import *
def alias(k):
    u=identity(k)
    return k,int(u['master']),u['low32']
def reserve():
    avoid=set(read(J/'exclude.gz'))
    for row in read(R/'docs/combat-deep-1/deep-exclude.gz')['rows']:avoid.update(map(int,row))
    for rr in read(NIGHT/'roles.gz').values():
        for row in rr:avoid.update(map(int,row[2:]))
    for path in (J/'registry').glob('*.gz'):
        v=read(path)
        avoid.update(row[0]for row in v['screen'])
        for row in v['clusters']:avoid.update(seed(row['master'],row['i'],a)for a in DECK)
    for values in read(M/'seeds.gz').values():
        for s in values:
            avoid.update(alias(s))
            for i in ORDER:
                for a in DECK:avoid.update(alias(seed(s,i,a)))
    for k in list(avoid):
        if k in range(2**32):avoid.update(alias(k))
    for k in range(2**21):
        if not 950000<=k<1000000:avoid.add(identity(k)['low32'])
    return avoid
def spaces():
    avoid=reserve()
    print('blocked',len(avoid),flush=True)
    counts={'dev':640,'diagnostic':640,'primary':3000,'battle':3000,'transfer':256}
    result={};rejected=0
    for name,n in counts.items():
        data=[]
        for s in sorted(range(950000,1000000),key=lambda x:sha(f'cm2/{name}/{x}'.encode())):
            keys=[s]+[2048*s+i for i in ORDER]+[2048*s+128+i for i in ORDER]
            ids={a for k in keys for a in alias(k)}
            if len(ids)!=len(keys)*3 or not avoid.isdisjoint(ids):rejected+=1;continue
            data.append(s);avoid.update(ids)
            if len(data)==n:break
        assert len(data)==n;result[name]=data
    return dict(lists=save('spaces.gz',result),counts=counts,rejected=rejected,
        rule='cm2/name/decimal SHA256 ascending in [950000,1000000). Reserve u21 folds outside gap, DEEP, night roles, historical screens, all MATH-1 pools/29 codes. Distinct raw/master/low32 across s, 2048*s+i (all explicit control additions) and R fixed encoding. Disjoint dev, diagnostic, primary, battle, transfer.')
def parents():
    assert git('rev-parse','HEAD')==BASE and git('branch','--show-current')=='research/m1-rep-9d2a'
    assert git('rev-parse','HEAD~1')==initial()['actual_head'] and git('rev-parse','HEAD~2')==read(M/'initial.json')['G6']
    assert not git('diff','HEAD','--','experiments/combat-math-1','experiments/combat-optimal-5','experiments/combat-optimal-4','experiments/panel-access-1')
    assert pinned(frozen())and not (DL/'lock.json').exists()
    assert {p.name for p in (L/'panel-access-1').iterdir()}=={'holds-v2.txt','run01'}
    for k,h in read(M/'initial.json')['panel']['access'].items():assert hashfile(L/k)==h
    assert math1.panel(R,None)==initial()['panel_audit_and_splits']['summary']
    deps=read(M/'dependencies.json')
    assert hashfile(M/'dependencies.json')==initial()['version_and_binary_hashes'] and source(HOME)==deps['code']and source(FOUR)==deps['four']
    for tag in ['g1','g3']:assert hashfile(J/f'build/{tag}/lab.exe')==deps['native_and_math'][tag]
    for k,h in deps['runtime']['weights'].items():assert hashfile(A/k)==h
    assert hashfile(native())==deps['runtime']['parent']
    for tag,mode in [('w4','wide'),('w8','wide8'),('ws','wideStat')]:
        assert builder.wide(mode).encode()==(M/f'build/{tag}/code.rs').read_bytes()
    assert builder.compact('fast').encode()==(M/'build/q1/code.rs').read_bytes()
    return dict(parent_lock=hashfile(M/'freeze.json'),manifest=hashfile(HERE/'manifest.json'),parent_seal=hashfile(M/'closed.json'),
        dependencies=hashfile(M/'dependencies.json'),old_builds=frozen()['code_and_cfg']['builds'],kit=source(KIT2),
        tool=hashfile(Path(read(M/'build/w8/meta.json')['args'][0])))
def initial2():
    Z2.mkdir(parents=True,exist_ok=True)
    assert not (Z2/'open.json').exists()and not git('diff','--cached','--name-only')
    obj=read(KIT2/'LOCK-TEMPLATE.json');deps=parents()
    info=spaces()
    receipt=dict(receipt=hashfile(access.RECEIPT),authority=hashfile(Path(access.__file__)),access=read(M/'initial.json')['panel']['access'],dev=[8192,2401],forbidden=4864)
    excluded={str(p.relative_to(W)):hashfile(p)for p in [M/'seeds.gz',J/'exclude.gz',R/'docs/combat-deep-1/deep-exclude.gz',NIGHT/'roles.gz',L/'panel-access-1/holds-v2.txt']}
    obj.update(at=now(),started='2026-12-26T12:58:28+08:00',phase='initial',head_full=BASE,toolchain=deps['tool'],working_tree=git('status','-sb'),
        host=dict(root=str(R),disk=safe(8e9),ram=ram(),cores=os.cpu_count(),python=sys.version,system=platform.platform()),
        eligibility_receipts=receipt,protected_aliases_sha256=save('exclude.json',excluded),domains_and_exclusions=info,
        dev_plan_sha256=save('dev.json',dict(old_stress=hashfile(M/'stress/16.gz'),conflict=hashfile(M/'qa/conflict-build-21121-new.gz'),
           panel=hashfile(M/'samples.json'),benchmark='dev in order i=0,4,7,19, 4 cells; selection and costs on development only')),
        source_and_binary_sha256=deps,rule_revision='V0_113_0, inspect pending attack timing before both arms',
        equivalence_contract='E1: complete finite mode 3 same leaf, integer bounds and witnessed original root ties. No crossing observations.',
        no_sl_checks='solver sees only public Game, State, horizon, scales, and budget. No private seed or physical identifiers.',
        timer_build_cache_protocol='Single worker alternating arms, same optimized build, empty caches per call, through witness and teardown. Reverse fresh services. CPU and internal ns separate.',
        secondary_analyses='P, equal depth C, C+ vs W0 and R intersection G6, same entrance actual HP; panel DEV_ONLY',
        unresolved_and_stop='Keep failures, never resample; freeze by development only. End after highest feasible tier, audit, local seal and commit.')
    obj={k:v for k,v in obj.items()if v is not None and k!='resources'}
    print(save('open.json',obj),save(D2/'INITIAL.json',obj),now())
if __name__=='__main__':initial2()
