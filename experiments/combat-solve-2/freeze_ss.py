from batch_ss import *
import forge_ss
def dependencies():
    deps=[access.RECEIPT,Path(access.__file__),M/'panel-split.csv',Z2/'inventory.gz',Zss/'survey.gz',Zss/'plan.json',
          Zs/'closed.json',Zs/'build/curve/code.rs',Zs/'build/curve/roll.exe',Zss/'compat.gz',Zss/'pilot.json',
          *[Zss/f'{t}-{j}.gz'for t in ('map','set')for j in ('A','AB','ABC')],
          *[KITss/k for k in ('START-HERE.md','CHECKS.md','rank_gaps.py')],
          *[M/f'{p}-all/index.json'for p in ('build','probe')]]
    for tag in ('ju','jd','start','b','final'):
        d=Zss/'build'/tag
        v=read(d/'meta.json')
        assert hashfile(d/'code.rs')==v['src'] and hashfile(d/'roll.exe')==v['binary']
        deps.extend(d/k for k in ('meta.json','code.rs','roll.exe'))
    for tag in ('g1','g3'):
        d=J/'build'/tag
        assert hashfile(d/'lab.exe')==read(d/'meta.json')['binary']['sha256']
        deps.extend([d/'lab.exe',d/'meta.json'])
    deps.extend(Z2/p for p in programs(['w','wl']))
    return {p.relative_to(W).as_posix():hashfile(p)for p in deps}
def invariant():
    assert git('rev-parse','HEAD')==BASEss and git('branch','--show-current')=='research/m1-rep-9d2a'
    assert not git('diff','--cached','--name-only')
    assert not git('diff','--name-only')
    auth()
    for tag in ('start','b','final','ju','jd'):
        s=forge_ss.legacy(tag=='jd')if tag in ('ju','jd')else forge_ss.source_ss(tag)
        assert s.encode()==(Zss/f'build/{tag}/code.rs').read_bytes()
def freeze():
    invariant()
    plan=read(Zss/'plan.json');rows=read(Zss/'set-ABC.gz')
    assert len(rows)==sum(plan['counts'])==56
    unique(rows)
    assert all(release(r,'ABC') and r['part']==('build'if i<40 else'probe')for i,r in enumerate(rows))
    assert all(sum(r['added']==[k]for r in rows[:40])==8 for k in 'ABC')
    archive=[Zss/f"pilot/{k}.gz" for k in PILOTSS]+[Zss/f"try/{r['rank']}.gz"for r in rows[6:40]]
    assert len(archive)==40
    fixed=dict(at=now(),tier='L+',base=BASEss,branch=git('branch','--show-current'),dependencies=dependencies(),
         code=srcss(),stage_sha=[hashfile(p)for p in archive],n=56,migration=16,control=PILOTSS,tests='DEV_ONLY',
         objective='Uncapped cumulative damage. Native finite HP. Terminal beam, at most 16 turns, 36 future barriers, 34000 edges per representative. Replan after actual reveal.',
         config=[4,3],pair='all, alternating U/D, audit all D edges, replay physical FULL; timing second pass reverse',
         timing='whole quote, encoding, Python transport and audit included. Physical CPU separate. Also replay fixed input search queries batched.',
         tolerance=0,identities=sha(raw(rows)),status='frozen')
    putss('lock.json',fixed)
    putss(Dss/'LOCK.json',fixed)
    print(fixed['identities'],fixed['at'])
def locked():
    v=read(Zss/'lock.json')
    assert read(Dss/'LOCK.json')==v
    for n,d in v['code'].items():assert hashfile(Hss/n)==d,n
    assert dependencies()==v['dependencies']
    rows=read(Zss/'set-ABC.gz');assert sha(raw(rows))==v['identities']
    unique(rows);auth();add_codes()
    return rows
if __name__=='__main__':freeze()
