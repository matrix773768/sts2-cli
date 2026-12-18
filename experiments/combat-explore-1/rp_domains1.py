"""Reconstruct legacy world identities. Audit the effective roster and matched assignment."""
from entry1 import *
from rp_register import identity,old_domains,DOMAINS
def main():
    safe();gc.disable()
    reg=registry();p=load(reg['source'])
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
    cfg=locked()
    assert sig(reg['roles']['confirm'][:cfg['supply']])==cfg['confirm']
    assert sig(reg['roles']['natural'][:cfg['runs']])==cfg['natural']
    oldhashes={donor(s) for s in issued};fresh={donor(i['seed']) for i in new}
    groups=set();origins=set();keys=set();data=[]
    for phase in ['pilot','main']:
        tasks=pilot_data(phase);u={}
        assert len({t['unit'] for t in tasks})==len(tasks)
        for t in tasks:
            e=t['entry']
            if e in u:
                a=u[e];assert {a['kind'],t['kind']}=={'pair_E','pair_G'}
                assert dict(a,kind=t['kind'],unit=t['unit'],explore=t['explore'])==t
                continue
            u[e]=t
            q,h=request(t);assert t['env']==donor(h['seed']) and h['seed'] in issued
            assert h['seed'] not in origins and t['seed'] not in oldkeys|allnew|keys
            keys.add(t['seed']);origins.add(h['seed'])
            assert not set(t['donors'])&fresh
            if t['source']!='natural':
                assert t['group'] not in groups|oldgroups;groups.add(t['group'])
                assert t['where']<t['floor'] and (t['room']!='Boss' or t['where']==30)
        assert len(u)*112==len(tasks)*108
        for b in sorted({t['block'] for t in tasks}):
            for g in TIERS:
                part=[t for t in tasks if t['room']==g and t['block']==b]
                assert len(part)==56 and len(set(t['entry'] for t in part))==54
                assert Counter(t['kind'] for t in part)==Counter(shared=14,extra=14,single_E=12,single_G=12,pair_G=2,pair_E=2)
                def group(a):
                    return Counter((t['source'],t['enc'],t['stratum']) for t in part if t['kind']=='shared' or t['kind'].endswith('_'+a))
                assert group('G')==group('E')
                assert Counter(k for k,a,h in group('E').elements())==Counter(natural=14,persistent=7,open=5,plain=2)
        menu=Counter(v for t in u.values() if t['source']!='natural' for v in set(t['donors']))
        actual={t['env'] for t in u.values()}
        assert set(menu)<=oldhashes
        data.append(dict(phase=phase,attempts=len(tasks),ancestry=len(u),groups=sum(t['source']!='natural' for t in u.values()),
           menu_links=sum(menu.values()),unique_donors=len(menu),max_reuse=max(menu.values()),multiple=sum(k>1 for k in menu.values()),
           reused_for_environment=len(set(menu)&actual),unique_decks=len({t['h'] for t in u.values()}),
           pilot_overlap=len(set(menu)&previous) if phase=='main' else None))
        previous=set(menu)
    report=dict(rosters=data,total_prior=len(chain),reserved=len(new),training=len(origins),domains=pin(Z/'registry.json.gz'),
       keys=len(keys),oldkeys=len(oldkeys),excluded_groups=len(oldgroups),rejected=len(reg['rejected']))
    print(report,flush=True);emit('domains.json',report)
if __name__=='__main__':main()
