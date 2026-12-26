from ctx import *
import compile5
DOM={'pilot':[950000,960000,480],'diag':[960000,970000,1100],'confirm':[970000,1000000,6000]}
def seeds():
    # OPT4/5 encodes (s,a,i) in a u32 but starts new_run(s).
    # Reserve even unused masters outside the hole in the old namespace.
    avoid=set(read(J/'exclude.gz'))
    for row in read(R/'docs/combat-deep-1/deep-exclude.gz')['rows']:avoid.update(map(int,row))
    for xs in read(NIGHT/'roles.gz').values():
        for row in xs:avoid.update(map(int,row[2:]))
    for path in (J/'registry').glob('*.gz'):
        v=read(path)
        for s,i,*_ in v['screen']:avoid.add(s)
        for r in v['clusters']:
            for a in DECK:avoid.add(seed(r['master'],r['i'],a))
    # Include all older known private domains, including diagnostic prefixes.
    avoid.update(identity(x)['low32'] for x in list(avoid) if 0<=x<2**32)
    prev={identity(i)['low32'] for i in range(2**21) if not 950000<=i<1000000}
    avoid.update(prev)
    count=len(avoid)
    result={}
    for name,(lo,hi,n) in DOM.items():
        accepted=[];reject=0
        for s in sorted(range(lo,hi),key=lambda s:sha(f'CM1/v1/{name}/{s}'.encode())):
            alias=set()
            # Reserve all four enemy variants and seven encodings, including folded identifiers.
            for k in [s]+[seed(s,i,a) for i in ORDER for a in DECK]:
                u=identity(k)
                alias.update((k,int(u['master']),u['low32']))
            if len(alias)!=87 or alias&avoid:
                reject+=1;continue
            accepted.append(s);avoid.update(alias)
            if len(accepted)==n:break
        assert len(accepted)==n
        result[name]=accepted
        print(name,len(accepted),reject,flush=True)
    return dict(sha=put1('seeds.gz',result),blocked=count,deep=hashfile(R/'docs/combat-deep-1/deep-exclude.gz'),
        rule='Disjoint gap in OPT5 namespace. Reject any seed, master or low32 collision with DEEP, all night roles, OPT5 exclude and screens, all earlier u21 master folds outside gap, and all new raw and derived aliases. Use 2048*s+32*a+i only as controller input.')
def start():
    lock=read(KIT1/'LOCK-TEMPLATE.json')
    assert git('branch','--show-current')==lock['branch'] and not git('diff','--cached','--name-only')
    head=git('rev-parse','HEAD')
    assert head.startswith(lock['parent']) and git('rev-parse','HEAD~1')==lock['G6']
    assert not git('diff','HEAD','--','experiments/combat-optimal-5','experiments/combat-optimal-4','experiments/panel-access-1')
    for line in (KIT1/'SHA256SUMS.txt').read_text().splitlines():
        h,name=line.split();assert hashfile(KIT1/name)==h
    for k,h in lock['panel']['access'].items():assert hashfile(L/k)==h
    search=read(DOC/'SEARCH.json');runtime=search['runtime']
    assert runtime==read(DOC/'LOCK.json')['confirm']['arm_runtime_hashes']
    for name,h in search['code'].items():assert hashfile(HOME/name)==h,name
    for name,h in runtime['weights'].items():assert hashfile(A/name)==h,name
    assert hashfile(native())==runtime['parent']
    assert (J/'build/v02/main.rs').read_bytes()==compile5.source5().encode()
    assert hashfile(J/'build/v02/roll.exe')==runtime['X']
    bins={}
    for tag in ['g1','g3','g4','m40b','grant32']:
        meta=read(J/'build'/tag/'meta.json')
        p=J/'build'/tag/('lab.exe'if tag.startswith('g')and tag!='grant32'else 'math.exe')
        h=hashfile(p)
        assert h==(meta['binary']['sha256']if isinstance(meta['binary'],dict)else meta['binary'])
        bins[tag]=h
    assert bins['g1']==runtime['PW']
    assert hashfile(J/'exclude.gz')==read(DOC/'INITIAL.json')['initial']['seed_domain_registry']['excluded']
    assert not (DL/'lock.json').exists()
    assert {p.name for p in (L/'panel-access-1').iterdir()}=={'holds-v2.txt','run01'}
    summary=math1.panel(R,None)
    assert len(list(math1.read(M/'panel-split.csv')))==8192
    parent=spec.paired if hasattr(spec,'paired')else None
    print('validated',summary,ram(),safe1(8e9),flush=True)
    meta=read(J/'build/v02/meta.json')
    deps=dict(runtime=runtime,native_and_math=bins,code=source(HOME),four=source(FOUR),tool=hashfile(Path(meta['args'][0])),
              version='V0_113_0',g6_source=meta['src'],package=source(KIT1),python=platform.python_version())
    lock.update(phase='initial',at=now())
    lock['initial'].update(actual_head=head,status=git('status','-sb'),root=str(R),assets=str(M),started='2026-12-26T11:32:33+08:00',
        version_and_binary_hashes=put1('dependencies.json',deps),panel_audit_and_splits=dict(split=hashfile(M/'panel-split.csv'),summary=summary,
        access=hashfile(Path(access.__file__)),receipt=hashfile(access.RECEIPT)),extra_reservations='No newer holds. No natural, training, policies, BV9 or XL. All panel siblings excluded, probe hidden until freeze.',
        controlled_seed_domains=DOM,alias_exclusions=seeds(),
        performance_protocol='V0_113_0, G6 SEARCH.json, identical quote limits, rotating order per cluster, reverse in fresh processes. CPU host+solver incl all quotes and fallback, physical native separate. FULL replay and whole semantic equality, zero tolerance.',
        resource_plan=dict(cores=os.cpu_count(),ram=ram(),free=safe1(),disk_floor=70000000000,pilot='serial then 4 and 10, measure bytes and RSS before tier',no_deadline=True))
    print(put1('initial.json',lock),put1(MD/'INITIAL.json',lock),now())
if __name__=='__main__':start()
