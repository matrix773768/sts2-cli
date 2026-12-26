from ctxs import *
import freeze3
SPEC=[(7,1,1),(7,3,1),(7,3,2),(7,1,2),(0,3,1),(0,1,2),(7,3,3),(7,1,3),(0,3,2),(7,3,2),(7,1,1),(0,1,3)]
def parents():
    assert git('rev-parse','HEAD')==BASEs and git('branch','--show-current')=='research/m1-rep-9d2a'
    assert not git('diff','--cached','--name-only') and not (DL/'lock.json').exists()
    unlock()
    assert hashfile(Z5/'closed.json')==read(H5/'manifest.json')['files']['seal']['sha256']
    refs=read(Z5/'open.json')['parents']
    for p,d in refs.items():assert hashfile(W/p)==d
    for n,h in read(Z5/'closed.json')['light'].items():assert hashfile(R/n)==h,n
    with gzip.open(Z5/'assets.jsonl.gz')as f:idx={r['path']:r['sha256']for r in map(json.loads,f)}
    for k in ['dev.gz','new.gz','reserve.gz','build/bounds/code.rs','build/bounds/meta.json']:
        p=Z5/k;h=hashfile(p);assert idx[p.relative_to(L.parent).as_posix()]==h;refs[str(p.relative_to(W))]=h
    assert (Z5/'build/bounds/code.rs').read_text()==chain4.chain_src().split('fn cost(g:G)')[0]+(H5/'bounds.rs').read_text()
    for p in [H5/'manifest.json',Z5/'closed.json',D5/'ROOTS.csv',D5/'STATES.csv',KITs/'START-HERE.md',KITs/'verify_pilot.py',PILOT/'detail.csv',PILOT/'near.cpp',PILOT/'protect.cpp']:
        refs[str(p.relative_to(W))]=hashfile(p)
    return refs
def plan():
    avoid=freeze3.init2.reserve();n=len(avoid)
    for space in read(Z2/'spaces.gz').values():
        for s in space:avoid.update(freeze3.ids(s))
    for s,v in read(Z3/'reserve.gz')['seeds']:
        assert v==freeze3.ids(s);avoid.update(v)
    for s,v in read(Z5/'reserve.gz')['seeds']:
        assert v==freeze3.ids(s) and avoid.isdisjoint(v);avoid.update(v)
    taken=len(avoid);ids=[];skip=0
    for s in sorted(range(950000,1000000),key=lambda s:sha(f'solve1/fresh/{s}'.encode())):
        v=freeze3.ids(s)
        if len(set(v))!=27 or not avoid.isdisjoint(v):skip+=1;continue
        ids.append([s,v]);avoid.update(v)
        if len(ids)==12:break
    assert len(ids)==12
    puts('reserve.gz',dict(n=n,taken=taken,seeds=ids,skip=skip))
    return [dict(name=f'U{j:02}',s=s,i=i,cell=c,turns=t)for j,((s,_),(i,c,t))in enumerate(zip(ids,SPEC,strict=True))]
def main():
    parents0=parents()
    for n in ['STATES.csv','ROOTS.csv']:
        def rows(p):
            with p.open(encoding='utf-8-sig')as f:return list(csv.DictReader(f))
        assert rows(D5/n)==rows(PILOT/n)
    roots=read(Z5/'dev.gz')+read(Z5/'new.gz')
    assert len(roots)==28
    o=dict(at=now(),gate=gate(),base=BASEs,status=git('status','-sb'),parents=parents0,dev=puts('dev.gz',roots),
           held=plan(),reserve=hashfile(Zs/'reserve.gz'),source=srcs(),rule='solve1/fresh/decimal SHA, all protected, M2, M3, M5 aliases excluded. M4 public prefix. All 12 after freeze, at most first 8 for optional paired continuation, no replacements.')
    print(puts('open.json',o));puts(Ds/'OPEN.json',o)
if __name__=='__main__':main()
