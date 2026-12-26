"""Closure conditions, in a new process after publication. No repair of failed observations."""
from freeze import checkdeps,isolation
from ctx import *
import builder
def raw_sources():
    f=frozen();assert pinned(f)
    deps=checkdeps()
    assert all(f['code_and_cfg'][k]==v for k,v in deps.items()if k!='files')
    for tag in ('q0','q1','check','exact','w4','w8','wg','ws'):
        d=M/'build'/tag;meta=read(d/'meta.json')
        src=(builder.wide if tag.startswith('w')else builder.compact)(meta['mode'])
        assert src.encode()==(d/'code.rs').read_bytes(),tag
        assert ['-O','-C','overflow-checks=on']==meta['args'][2:5]
    assert isolation()==f['controlled_plan']['alias_count']
    assert hashfile(M/'dev0/build.gz')==f['real_sampling_plan']['screen_build']
    assert hashfile(M/'plan.csv')==f['controlled_plan']['csv'] and hashfile(M/'screen.gz')==f['controlled_plan']['screen']
    screen=read(M/'screen.gz');plan=read(M/'plan.json')
    assert [r[0]for r in screen]==pool1('confirm')[:len(screen)]
    assert sorted(r[:4]for r in screen if r[4])==sorted([v['master'],v['i'],*v['hp']]for v in plan)
    assert plan==sorted(plan,key=lambda r:sha(raw(['math1/order',r['master']])))
    assert len(plan)==len(set(v['master']for v in plan))==1920
    print('sources and isolation verified',now(),flush=True)
def main():
    raw_sources()
    for v in ('high','first','reverse'):
        done=read(M/v/'done.json');start=read(M/v/'start.json')
        assert done['size']==sum(p.stat().st_size for p in (M/v).glob('*.gz'))
        assert sum(read(M/v/f'worker{j}.json')['total']for j in range(start['n']))==14*len(done['shards'])
    d=read(M/'comparisons.json')
    lock=frozen()
    for name in ['first','reverse']:
        info=d[name]
        supplied=math1.paired(math1.read(M/'plan.csv'),math1.read(M/f'{name}-results.csv'),480)
        assert raw(supplied)==raw(info['official'])
    assert len(list(math1.read(MD/'CELLS.csv')))==56
    assert len(list(math1.read(M/'coverage.csv')))==16384
    summary=read(M/'transfer.json')
    assert summary['history']['unresolved']==0
    assert len(read(M/'read/after.gz'))==32
    assert len(read(M/'qa/bridge.gz'))==28
    assert len(read(M/'qa/full.gz')['rows'])==240
    assert len(read(M/'qa/extra.gz')['rows'])==8
    assert len(read(M/'qa/conflict-build-21121-new.gz')['history'])==7
    for part in ('build','probe'):
        x=read(M/f'read/{part}.gz')
        v=summary[part]
        assert len(x['rows'])==v['attempts']
        assert x['counts']['P']==v['p']
        for arm in ('new','old'):
            z=[r['ok'][arm]for r in x['rows']if arm in r['ok']]
            assert x['counts'][arm]==len(z)==v['scores'][arm]['n']
            assert sum(y['cpu']for y in z)==v['scores'][arm]['cpu_ms']*1e6
            assert sum(y['loss']for y in z)==v['scores'][arm]['loss']
    diffs=Counter()
    for name,v in d.items():
        diffs.update(v['official']['discrepancies'])
        diffs['all_fields']+=len(v['unequal'])
        diffs['reverse']+=sum(map(len,v.get('reverse_diff',{}).values()))
    ratios=[d[n]['audit']['cpu_m_over_g']for n in ('first','reverse')]
    result=dict(at=now(),lock=hashfile(M/'freeze.json'),free=safe1(),a_diffs=diffs,ratios=ratios,
        challenge=not sum(diffs.values())and ratios[0]<=1.1,verified_b=140,conflicts_b=1,part='L+',sources=newpieces())
    print({k:v for k,v in result.items()if k!='sources'})
    put1('review-final.json',result)
if __name__=='__main__':
    if len(sys.argv)==1:main()
    else:raw_sources()
