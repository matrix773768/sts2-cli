from opt import *
def start():
    m=read(PACK/'LOCK-TEMPLATE.json')
    head=git('rev-parse','HEAD')
    assert head.startswith(m['parent'])and m['branch']==git('branch','--show-current')and not git('diff','--cached','--name-only')
    for row in (PACK/'SHA256SUMS.txt').read_text('utf8').splitlines():
        h,n=row.split();assert hashfile(PACK/n)==h
    assert hashfile(PACK/'check5.py')==hashfile(HOME/'check5.py')
    for n in ['REPORT','RULES','ONLINE','DECISIONS','VERIFY','REPRODUCE','SURVEY']:(D/(n+'.md')).read_text('utf8')
    for n in ['REPORT','FIXED-RESULTS']:(R/'docs/combat-night-20261224'/(n+'.md')).read_text('utf8')
    m4=read(K/'lock.json');z=read(K/'open.json')
    assert hashfile(D/'LOCK.json')==hashfile(K/'lock.json')
    for p,h in z['weights'].items():assert hashfile(A/p)==h
    assert source(K2/'build/h2/source')==z['engine']
    for n,s in z['rules'].items():assert source(CORE/n/'src')==s
    assert hashfile(native())==m4['confirmation_lock']['code_and_weights']['native']
    store('build/v1/meta.json',read(K/'build/v1/meta.json'))
    assert hashfile(POOL/'done.json')==read(POOL/'verified.json')['sha']==read(POOL/'verified.json')['sha']
    assert hashfile(POOL/'map.gz')==read(POOL/'done.json')['donors']
    assert hashfile(NIGHT/'roles.gz')==read(NIGHT/'protocol.json')['sha_roles']
    meta=read(NIGHT/'roles.gz')
    allow={x[3]for k in ['fixed_development','prior_development']for x in meta[k]}
    protect={x[3]for x in meta['do_not_open']}
    ban={int(j)for rows in meta.values()for x in rows for j in x[2:]}
    groups=read(DL/'open.json')['groups'];held=set()
    for k in ['whole','eligible']:
        f=DL/(k+'.gz')
        assert hashfile(f)==groups[k][0]
        held|={r['world_key']for r in read(f)}
    assert len(held)==sum(groups[k][2]for k in ['whole','eligible'])
    v=panel();assert len(v)==8192
    keys={r['world_key']for r in v}
    assert not keys&protect and keys<=allow
    which={k:'excluded'if k in held else 'transfer'if int(sha(('opt5/hold/'+k).encode())[:10],16)%4==0 else 'dev'for k in sorted(keys)}
    sd=store('split.gz',which)
    for p in (K,ONE,L/'combat-optimal-2/run01'):
        ban.update(r[0]for v0 in read(p/'design.json').values()for r in v0)
    for p in (L/'combat-optimal-1/run01/design').glob('*.json'):
        for r in read(p):ban.update((r[0],r[0]//8))
    ban.update(range(100000))
    bh=store('exclude.gz',sorted(ban))
    seedreg=dict(excluded=bh,development=[100000,550000],validation=[550000,700000],challenge=[700000,850000],projection=[850000,950000],confirmation=[1000000,2097152],protocol='SHA256(OPT5/v1/domain/j), first 12 hex mod domain, range half-open. Skip excluded masters and duplicates. Condition only on HP at a=0. No controlled input from old fights.')
    m.update(phase='initial',at=now())
    m['clock'].update(started_local=START,deadline_local='2026-12-26T09:49:03+08:00',monotonic_origin=MONO,measured=[time.monotonic(),time.time()],free=safe(20e9))
    assets=dict(native=hashfile(native()),weights=z['weights'],engine=sha(raw(z['engine'])),rules=sha(raw(z['rules'])),cfg=m4['confirmation_lock']['code_and_weights']['cfg'],parent=hashfile(K/'lock.json'),roles=hashfile(NIGHT/'roles.gz'),index=hashfile(POOL/'done.json'),reserved=groups)
    m['initial'].update(actual_head=head,assets_and_baseline_hashes=assets,source_exclusions='DEEP do_not_open, DL1 eligible and whole entire donor keys. Reserved metadata only. No natural play, outcomes, unpublished roles or new training.',donor_split_hash=sd,seed_domain_registry=seedreg,coverage_protocol='All Act1 Weak/Normal b2 rank. Read permitted pre-action entries only. Rank support bundles on dev. Keep censored history and unknowns separate. No substitution.',transfer_reserve='SHA256(opt5/hold/+world_key)[:10] mod 4 == 0, same group for all rows. Challenge uses disjoint controlled builds and master domain after search freeze.',memory_and_workers='16 logical, 32 GiB. pilot serial, max 10 workers on memory evidence. 70GB floor plus forecast. Leave 1.3 x remaining confirm/review +1200s. Stop by earlier clock.')
    o=dict(start=START,commit=head,status=git('status','--porcelain','--untracked-files=all'),branch=m['branch'],monotonic=MONO,path=str(R),pack=source(PACK),kit_zip=hashfile(Path.home()/'Downloads/COMBAT-OPTIMAL-5-NIGHT.zip'),code=source(HOME),space=safe())
    store('open.json',o);store('initial.json',m);print(publish('INITIAL.json',m),now(),left(),Counter(which.values()),Counter(which[r['world_key']]for r in v),len(ban))
if __name__=='__main__':start()
