"""Check asset identities, world splits, label accounting and reconstructed sample keys."""

from collections import Counter

from rg_contract import ASSET, OUT, RAW, bindings, read, sha, source_check, write
from rg_runtime import seed_for


def pins(value):
    if isinstance(value,dict):
        if {'path','sha256','bytes'}<=value.keys():yield value
        for child in value.values():yield from pins(child)
    elif isinstance(value,list):
        for child in value:yield from pins(child)


def check(pin,checked):
    key=(pin['path'],pin['sha256'])
    if key in checked:return
    p=ASSET/pin['path']
    assert p.stat().st_size==pin['bytes'] and sha(p)==pin['sha256'],p
    checked.add(key)
    if '/indices/' in key[0] or '-index.json' in key[0]:
        for asset in pins(read(p)):check(asset,checked)


def labels(split,seen):
    pointer=OUT/f'labels-{split}.json'
    if not pointer.exists():return None
    ledger=read(ASSET/read(pointer)['index']['path'])
    trace=[]
    counts=Counter()
    reasons=Counter()
    worlds=set()
    routes=0
    deployable=0
    terminal=0
    same_first=0
    selected=0
    roots=set()
    for pin in ledger['assets']:
        shard=read(ASSET/pin['path'])
        current=Counter()
        for root in shard['menus']:
            q=root['job']
            world=q['seed']
            source_check(split,[world])
            identity=(world,tuple(q['prefix']))
            assert identity not in roots
            roots.add(identity)
            cs=root['candidates']
            assert 2<=len(cs)<=4 and len({tuple(c['trace']) for c in cs})==len(cs)
            labels=['original',*[str(i) for i in range(ledger['primary']+ledger['repeat'])]]
            for c in cs:
                assert set(c['labels'])==set(labels)
                current.update(z['status'] for z in c['labels'].values())
            main=[str(i) for i in range(ledger['primary'])] or ['original']
            verified=all(c['labels'][k]['status']=='verified' for c in cs for k in {*main,'original'})
            assert verified==root['label_valid']
            chosen=verified and selected<ledger['limit']
            if verified:
                for c in cs:
                    expected=sum(c['labels'][k]['hp'] for k in main)/len(main)
                    assert c['target']==expected
            if chosen:
                selected+=1
                worlds.add(world)
                routes+=len(cs)
                deployable+=root['deployable']
                terminal+=sum(bool(c['board'].get('terminal')) for c in cs)
                same_first+=len({c['trace'][0] for c in cs})<len(cs)
                reasons.update(c['reason'] for c in cs)
            trace.append(dict(world=world,prefix=q['prefix'],selected=chosen,
                              sample=[seed_for(world,len(q['prefix']),'condition',i)
                                      for i in range(ledger['primary']+ledger['repeat'])]))
        assert dict(current)==shard['counts']
        counts.update(current)
    assert counts==ledger['counts'] and len(roots)==ledger['tried']
    assert seen.isdisjoint(worlds)
    seen.update(worlds)
    file=RAW/'indices'/f'{split}-sample-identities.json.gz'
    write(file,trace)
    return dict(roots=selected,worlds=len(worlds),routes=routes,deployable=deployable,terminal=terminal,
        same_first_distinct_routes=same_first,reasons=dict(reasons),
        labels=dict(counts),index=bindings(file),attempted_roots=len(roots))


def main():
    checked=set()
    records=[]
    receipts=[]
    splits={}
    sources=set()
    for split in ('pilot','train','dev','confirm'):
        item=labels(split,sources)
        if item:
            check(item['index'],checked)
            splits[split]=item
    for path in sorted(OUT.glob('*.json')):
        if path.name=='archive.json':continue
        data=read(path)
        records.append(dict(file=path.name,sha256=sha(path),bytes=path.stat().st_size))
        for obj in pins(data):check(obj,checked)
        if 'phase' in data:
            log=RAW/data['log']
            assert data['drained'] and log.is_file()
            receipts.append(dict(file=path.name,phase=data['phase'],args=data['args'],exit=data['exit'],
                forced=data['forced'],wall=data['end']-data['begin'],cpu=data['cpu'],log=bindings(log)))
    synced={}
    for mode in ('main','repeat','zero'):
        fit_path=OUT/f'fit-{mode}.json'
        if not fit_path.exists():continue
        fit=read(fit_path)
        step=fit['history'][-1]['step']
        prefix='' if mode=='main' else mode+'-'
        evaluated=OUT/f'menu-confirm-{prefix}equal-{step}.json'
        if evaluated.exists():
            synced[mode]=dict(step=step,checkpoint=fit['latest'],results=evaluated.name,
                              results_sha256=sha(evaluated))
    out=dict(verified=len(checked),repository=records,job_receipts=receipts,samples=splits,
             synchronized_model_evaluation=synced)
    write(OUT/'archive.json',out)
    print('verified',len(checked),'assets',len(records),'repository ledgers',
          {k:(v['roots'],v['worlds'],v['routes']) for k,v in splits.items()},flush=True)


if __name__=='__main__':
    main()
