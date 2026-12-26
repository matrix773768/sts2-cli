"""Record ancestry and fresh DEV identities before measuring the candidates."""
from ctx5 import *
import freeze3
SPEC=[(0,3,1),(0,3,2),(0,3,3),(7,3,1),(7,3,2),(7,3,3),(7,1,2),(0,1,2)]
def parents():
    assert git('rev-parse','HEAD')==BASE5 and git('branch','--show-current')=='research/m1-rep-9d2a'
    assert not git('diff','--cached','--name-only') and not (DL/'lock.json').exists()
    unlock()
    refs=read(Z4/'open.json')['parents']
    for p,d in refs.items():assert hashfile(W/p)==d
    meta=read(H4/'manifest.json')
    def verify(v):
        p=L.parent/v['path'];assert hashfile(p)==v['sha256'];return p
    idx=verify(meta['files']['index']);seal=read(verify(meta['files']['seal']))
    assert seal['index']==meta['files']['index']
    for k,h in seal['light'].items():assert hashfile(R/k)==h,k
    with gzip.open(idx)as f:entries={r['path']:r['sha256']for r in map(json.loads,f)}
    paths=[Z4/p for p in ['open.json','roots.gz','chain.json','build/chain/code.rs','build/chain/roll.exe','build/chain/meta.json','build/fast/code.rs','proof/fork-954464.gz']]
    paths.extend(Z4/f'proof/P{j:02}.gz'for j in (*range(6),9,10,11))
    paths.extend(Z4/f'pairs/{j}.gz'for j in (1,4,5))
    for p in paths:
        h=hashfile(p);assert entries[p.relative_to(L.parent).as_posix()]==h
        refs[str(p.relative_to(W))]=h
    assert chain4.chain_src().encode()==(Z4/'build/chain/code.rs').read_bytes()
    for p in [H4/'manifest.json',Z3/'reserve.gz',*KIT5.glob('*.*')]:
        refs[str(p.relative_to(W))]=hashfile(p)
    return refs
def plan():
    avoid=freeze3.init2.reserve();n=len(avoid)
    for space in read(Z2/'spaces.gz').values():
        for s in space:avoid.update(freeze3.ids(s))
    for s,v in read(Z3/'reserve.gz')['seeds']:
        assert v==freeze3.ids(s);avoid.update(v)
    taken=len(avoid);ids=[];skip=0
    for s in sorted(range(950000,1000000),key=lambda s:sha(f'cm5/fresh/{s}'.encode())):
        v=freeze3.ids(s)
        if len(set(v))!=27 or not avoid.isdisjoint(v):skip+=1;continue
        ids.append([s,v]);avoid.update(v)
        if len(ids)==16:break
    assert len(ids)==16
    put5('reserve.gz',dict(n=n,taken=taken,seeds=ids,skip=skip))
    panel=[dict(name=f'N{j:02}',s=s,i=i,cell=c,turns=t)for j,((s,_),(i,c,t))in enumerate(zip(ids,SPEC))]
    pairs=[dict(s=s,i=i,cell=c)for (s,_),(i,c,_)in zip(ids[8:],SPEC)]
    return panel,pairs
def main():
    refs=parents()
    panel,pairs=plan()
    o=dict(head=BASE5,at=now(),parents=refs,gate=gate(),status=git('status','-sb'),source=src5(),
           reserve=hashfile(Z5/'reserve.gz'),panel=panel,pairs=pairs,
           rule='cm5/fresh/decimal SHA order, exclude protected aliases + all M2/M3. First 8: M4 public prefix right Bash/Strike, R, D then end. No replacement. Next 8 only for optional FULL. 17 historical + 3 posthoc. Keep N unopened before model lock.')
    print(put5('open.json',o));put5(D5/'OPEN.json',o)
    rows=read(Z4/'roots.gz')
    for j in [1,4,5]:
        x=read(Z4/f'pairs/{j}.gz');a,b=[x['runs'][k]['row']for k in ['C1','D2']]
        for p,q in zip(a['parts'],b['parts']):
            assert [p[k]for k in ('at','hp','root')]==[q[k]for k in ('at','hp','root')]
            if p['tries'][0]['path']!=q['tries'][0]['path']:break
        else:raise AssertionError(j)
        at=p['at'];assert a['tape'][:at]==b['tape'][:at]
        r=dict(name=str(x['pt']['s']),st=p['root'],hp=p['hp'],public=sha(raw([p['root'],p['hp']])),
               i=7,mask=4 if j==1 else 12,at=at,tape=a['tape'][:at],inp=x['inp'])
        print(r['name'],at,r['hp'],r['st']);rows.append(r)
    print(put5('dev.gz',rows))
if __name__=='__main__':main()
