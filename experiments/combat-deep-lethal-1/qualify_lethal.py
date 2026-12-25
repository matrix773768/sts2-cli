"""Pin both old paths against the already sealed cross-build witnesses before screening."""
from context25 import *
def parity(tag,build):
    f=spec(tag,build,dict(role='old path parity',parent=fh(K/'closed.json')))
    boot(f);pool,_=xp.roster('b2',128)
    results={}
    for i,r in enumerate(read(K/'pilot.gz')[:8]):
        b=loadfight(r,pool[r['world_key']])
        for k,c in [('P',eng.P),('N',width())]:
            old=read(K/'legacy'/f'{i}-{k}.gz')
            a=cut(b,dict(c,nticks=True))
            name=f'{i}-{k}.gz'
            if not pair_eq(old,a):
                emit(f/'difference.gz',[i,k,old,a]);raise AssertionError(name)
            results[name]=emit(f/name,a)
    emit(f/'pass.json',results);print('parity',len(results))
def missed(tag,build,scan):
    q=DL/scan;start=read(q/'start.json')
    assert start['domain']=='dev'or (DL/'lock.json').exists()
    rows=read(DL/(start['domain']+'.gz'))[:start['entries']]
    assert start['roster']==sig(rows)
    f=spec(tag,build,dict(scope='off-trigger sample: original hash 1 in 53, random sub-sample up to 64 nontrivial single-foe negatives',pinned=fh(q/'done.json')))
    boot(f)
    pool,_=xp.roster('b2',128);counts=Counter();miss=[]
    for m,h in read(q/'done.json')['files'].items():
        p=q/'parts'/(m+'.gz');assert fh(p)==h
        for i,record in read(p)['rows']:
            for a in record['miss']:
                counts[a['why']]+=1
                if a['why'] not in ('far','choice'):continue
                r=rows[i];assert r['world_key']==m
                j=len(a['tape'])
                assert int(sig(['off',r['entry_key'],j])[:8],16)%53==0
                miss.append((sig(['negative',r['entry_key'],j]),r,a))
    result=[]
    for code,r,a in sorted(miss)[:64]:
        b=loadfight(r,pool[r['world_key']]);z=cut(b,dict(width(),tx_force=a['tape']))
        t=head(z)
        assert t['submission']['public']==a['pub']
        wins=[y['actions']for y in t['options']if y['end'].get('terminal')and y['end']['hp']>0]
        result.append(dict(why=a['why'],root=r['entry_key'],j=len(a['tape']),code=code,wins=wins,proof=emit(f/(code+'.gz'),z)))
    emit(f/'summary.json',dict(counts=counts,checked=result))
    print('random offscreen',counts,len(result),'W immediate hit',sum(bool(z['wins'])for z in result))
if __name__=='__main__':
    (parity if sys.argv[1]=='parity'else missed)(*sys.argv[2:])
