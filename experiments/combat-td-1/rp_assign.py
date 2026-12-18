from paired import *
RULE=HOME/'design.json'
def register():
    gate()
    v=pin(HOME/'pilot-v1.json.gz');p=obj(open_pin(v))
    assert p['cold']==pin(COLD)
    for name in ARMS[1:]:
        assert all(p['coverage'][f'{name}/2/{r}/{k}'] for r in TIERS for k in ('inner','det'))
    assert read(HOME/'plan.json')['source']==pin(X/'design/partition.json.gz')
    return put(RULE,dict(at=now().isoformat(),plan=pin(HOME/'plan.json'),cold=pin(COLD),pilot=v,steps=[1280,1024],
        arms=ARMS,target=256,unit='unique ancestor per room. top 256 per room from all 1024, no replacement',
        sample=64,keys=8,condition='first 64 recoverable deployed / ancestor sorted by hash. one alternative by path hash',
        readout='actual Y, empirical win, drinks, paired 95% ancestor percentile, no qualification, no formal inference',
        rank='sign of mean Y(deployed) - mean Y(second) on 8 shared keys; three possibilities including tie',
        missing='incomplete triplets excluded symmetrically and listed',implementation=sha(HERE/'paired.py'),
        domains='engineering and trial separate from natural and diagnostic confirmation; never reused as confirmation'))
def allocate():
    rule=read(RULE)
    assert rule['cold']==pin(COLD)
    refs=pin(HOME/'sources-1024.json');data=read(open_pin(refs))
    seeds=obj(X/'design/partition.json.gz')['roles']['paired']
    paths={};pool={t:defaultdict(list) for t in TIERS}
    for ref in data['parts']:
        batch=read(open_pin(ref))
        meta=obj(open_pin(batch['index']))
        for s,path in zip(batch['extra']['seeds'],meta['parents'],strict=True):
            paths[s]=path
        for s,j,room,k,enc in batch['extra']['eligible']:
            pool[room][s].append(dict(seed=s,j=j,room=room,start=k,enc=enc,parent=paths[s]))
    assert list(paths)==seeds
    entries=[]
    for room in TIERS:
        group=pool[room]
        for s in sorted(group,key=lambda i:digest(['DATA1-pair',room,i]))[:rule['target']]:
            entries.append(min(group[s],key=lambda x:digest(['DATA1-entry',room,s,x['start']])))
    roots=[];miss=[];keys=set()
    for s in sorted(paths,key=lambda i:digest(['DATA1-C',i])):
        if len(roots)>=rule['sample']:break
        if not any(s in p for p in pool.values()):continue
        q=obj(open_pin(paths[s]))
        if not q['roots']:miss.append(s);continue
        j,item=min(enumerate(q['roots']),key=lambda pair:digest(['DATA1-root',s,pair[1]['id']]))
        physical(item,q['data']['world']);item=slate(item)
        seq=sample_keys('trial',item,rule['keys'])
        assert not keys.intersection(seq) and all(k>2**32 for k in seq)
        keys.update(seq)
        roots.append(dict(seed=s,j=j,id=item['id'],start=item['start'],room=item['room'],parent=paths[s],
                     keys=seq,slate=digest(item),common=digest(item['candidates'][0]['endpoint'])))
    print(len(entries),len(roots),len(miss),flush=True)
    return put(SELECTION,dict(allocation=pin(RULE),source=refs,at=now().isoformat(),eligible={k:len(v) for k,v in pool.items()},
                     entries=entries,roots=roots,unavailable=miss))
if __name__=='__main__':
    if not RULE.exists():print(register())
    if sys.argv[1]=='allocate':print(allocate())
