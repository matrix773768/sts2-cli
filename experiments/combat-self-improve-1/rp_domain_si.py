"""Cold independent census of roots, canonical ancestors, components and aliases."""
from rp_roots_si import *
from rp_register import identity,old_domains,DOMAINS
def main():
    safe();gc.disable()
    reg=obj(Z/'ids.json.gz');p=load(reg['source'])
    past,rows=old_domains()
    chain=[*past,*rows]
    for n in (9,10,11):chain.extend(read(T.with_name('outer-replay-'+str(n))/'results/config.json')['canon'])
    for r in p['sources']:chain.extend(load(r)['canon'])
    issued=set(p['act'])
    for base,n in DOMAINS.values():issued.update(range(base,base+n))
    issued.update(sum(p['roles'].values(),[]));issued.update(x[1] for x in p['blocked'])
    chain.extend(identity(i) for i in sorted(issued))
    chain.extend(obj(REG)['reserved'])
    chain.extend(obj(REG.parents[1].parent/'combat-train-1-natural/main/plan.json.gz')['reserved'])
    chain.extend(obj(CEX/'registry.json.gz')['reserved'])
    new=[identity(z['seed']) for z in reg['reserved']]
    assert new==reg['reserved']
    for k in ['canon','seed','master','low32']:
        u={r[k] for r in new}
        assert len(u)==len(new) and not any(z[k] in u for z in chain)
    assert set(sum(reg['roles'].values(),[]))=={z['seed'] for z in new}
    allnew={v for r in new for v in (r['seed'],r['low32'])}
    oldkeys=set();oldgroups=set()
    for phase in ('one','two','elite'):
        for f in (CD/phase/'issued').glob('*.json'):
            for row in read(f):
                oldgroups.add(row['group']);oldkeys.add(row['search'])
                if row['battle']!=None:oldkeys.add(row['battle']%(1<<32))
    oldgroups.update(t['group'] for t in obj(CD/'groups.json.gz')['rows'])

    oldkeys.update(v['seed'] for v in obj(CEX/'frame.json.gz'))
    prior=[v for r in ('pilot','main') for v in obj(CEX/(r+'-order.json.gz'))]
    oldgroups.update(v['group'] for v in prior)
    with np.load(open_pin(read(U/'index.json')['components'])) as f:
        reject=set(map(int,np.flatnonzero(f['quarantine'])))
        assert len(reject)==106
    oldgroups.update(reject)
    banned=set(obj(Z/'reserved.json.gz'))
    cfg=plan()
    oldhashes={donor(s) for s in issued};fresh={donor(i['seed']) for i in new}
    groups=set();origins=set();keys=set();data=[];previous=set();scenes=Counter()
    frame=obj(Z/'frame.json.gz');allmenus=Counter()
    for i in range(cfg['g']+1):
        mode='main' if i else 'pilot';safe();rows=order(mode,i or 1)
        n=cfg['n'] if i else 128
        offset=128+(i-1)*2560 if i else 0
        assert len(rows)==n and {r['entry'] for r in rows}==set(range(offset,offset+n))
        for t in rows:
            assert all(t[k]==v for k,v in frame[t['entry']].items())
            q,h=request(t);assert t['env']==donor(h['seed']) and h['seed'] in issued
            assert h['seed'] not in origins and t['seed'] not in keys and t['seed'] not in allnew
            assert t['seed'] not in banned and t['seed'] not in oldkeys and t['env'] not in fresh
            keys.add(t['seed']);origins.add(h['seed'])
            assert not set(t['donors'])&fresh
            if t['source']!='natural':
                assert t['group'] not in groups and t['group'] not in oldgroups
                groups.add(t['group'])
                assert t['where']<t['floor'] and (t['room']!='Boss' or t['where']==30)
            scenes[(i,t['room'],t['source'],t['enc'],t['stratum'])]+=1
        for r in TIERS:
            assert Counter(t['source'] for t in rows if t['room']==r)==Counter(natural=n//4,persistent=n//8,open=n//8)
        menu=Counter(v for t in rows if t['source']!='natural' for v in set(t['donors']))
        actual={t['env'] for t in rows}
        assert set(menu)<=oldhashes
        data.append(dict(gen=i,ancestry=n,groups=n//2,unique_donors=len(menu),max_reuse=max(menu.values()),
           menu_links=sum(menu.values()),multiple=sum(k>1 for k in menu.values()),common_prior=len(set(menu)&previous),
           reused_for_environment=len(set(menu)&actual),unique_decks=len({t['h'] for t in rows})))
        previous.update(menu);allmenus.update(menu);print(i,len(origins),flush=True)
    report=dict(rosters=data,total_prior=len(chain),reserved=len(new),training=len(origins)-128,domains=pin(Z/'ids.json.gz'),
        keys=len(keys),oldkeys=len(oldkeys),excluded_groups=len(oldgroups),rejected=len(reg['rejected']),quarantine=len(reject),
        unique_menu_donors=len(allmenus),links=sum(allmenus.values()),max_reuse=max(allmenus.values()),strata=[[*k,v] for k,v in sorted(scenes.items())])
    print(put(Z/'domain.json',report))
if __name__=='__main__':main()
