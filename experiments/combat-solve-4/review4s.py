"""Cross-foot the archived outputs. Does not import the new rule engine, cohort filter or table writer."""
from ctx4s import *
from scan3s import baseline
def rows(name):
    with (D4s/(name+'.csv')).open('r',encoding='utf8',newline='')as f:return list(csv.DictReader(f))
def review():
    baseline()
    cfg=read(Z4s/'lock.json');assert cfg==read(D4s/'LOCK.json')
    assert libs()==cfg['library']==read(Z4s/'clean.json')['library']
    for k,h in cfg['inputs'].items():assert hashfile(Z4s/k)==h
    for k,h in cfg['adapter'].items():assert hashfile(H4s/k)==h
    for k,h in cfg['driver'].items():assert hashfile(H4s/k)==h
    assert cfg['binary']==hashfile(Z4s/'build/candidate/service.exe')
    assert read(D4s/'LINEAGE.json')['game']=='V0_113_0'
    clean=read(Z4s/'clean.json')
    assert not clean['dependencies']and not clean['features']
    for x in clean['executions']:
        assert x['read_ops']==x['read_bytes']==0 and ('7 passed'in x['output']or '189/216'in x['output'])
    assert not any((Z4s/t).exists()for t in ('target','scratch','cargo-home'))
    items=read(Z4s/'disposable.json')['files']
    assert sum(v['size']for v in items)==read(Z4s/'cleanup.json')['logical']
    scope=read(Z4s/'scope-candidate.gz')
    assert len(scope)==8192 and len(set(t['entry']for t in scope))==8192
    index={r['rank']:r for r in scope};stats=Counter();counts=Counter()
    for r,d in zip(scope,read(Z3s/'ledger.gz'),strict=True):
        assert r['rank']==d['rank']and r['gaps']==d['gaps']
        z=r['gaps']
        if not z:assert r['stage']=='base'
        if r['stage']!='deny':
            kind='base'if not z else 'joint'if len(z)>1 else {'roll':'volley','auto-play':'forced','joint.effects':'profile','joint.roster-effects':'roster'}[z[0]]
            assert r['stage']==kind
            for k in (r['room'],'all'):
                stats[k,'menu']+=1;counts[k,kind,'menu']+=1
                stats[k,'prior']+=int(not z)
    cohort=read(Z4s/'selected.gz')
    assert cfg['selected']==sha(raw(cohort))and len(cohort)==len({r['donor'] for r in cohort})==38
    old={r['donor']for r in read(Z3s/'set.gz')+read(Zss/'set-ABC.gz')}
    evidence={};allq=rows('QUOTES');offset=0;totals=Counter()
    for i,(r,b,m)in enumerate(zip(cohort,rows('BATTLES'),rows('EVENTS'),strict=True)):
        rank=r['rank'];tag=f'C{i+1:02d}';assert index[rank]==r
        assert r['part']==b['part']==('build'if i<30 else'probe')
        if i>=6:assert r['donor']not in old
        assert b['case']==tag==m['case']and b['source']==r['stage']and b['room']==r['room']
        p=read(Z4s/f'run/{rank}.gz');cold=read(Z4s/f'cold/{rank}.gz')
        assert hashfile(Z4s/f'cold/{rank}.gz')==b['cold']
        a=p['U'];z=p['D']
        for k in ['states','full','loss','tape','dead','terminal']:assert a[k]==z[k]
        if i<6:
            prior=read(Z3s/f'run/{rank}.gz')['D']
            assert prior['full']==z['full']and prior['states']==z['states']
            for x,y in zip(prior['quotes'],z['quotes'],strict=True):
                assert all(x[k]==y[k]for k in x if k not in ('ns','fast','guards'))
        assert cold['refs']['U']==cold['refs']['D']and cold['refs']['D']['receipt']==z['full']['fingerprint']
        paid=sum(max(0,p-q)for v in z['full']['paid'] for p,q in v)
        assert paid==z['loss']==int(b['loss'])==sum(e[4]for e in cold['events'])
        assert z['tape']==[e[3] for e in cold['events']]
        assert [e[2]for e in cold['events']]==[v for q in z['quotes']for v in q['path']]
        assert len(z['tape'])==int(b['actions'])and len(cold['sides'])==int(b['other'])
        assert len(cold['rolls'])==int(b['rolls'])
        for x,y in zip(a['quotes'],z['quotes'],strict=True):
            assert all(x[k]==y[k]for k in x if k not in ('ns','fast','guards'))
            q=allq[offset];offset+=1
            assert q['case']==tag and int(q['edges'])==y['edges']and 0<=int(q['unrepresented'])==y['unseen']<y['den']
        assert list(map(int,list(m.values())[1:]))==list(map(sum,zip(*z['events'])))
        if tag=='C32':
            v=z['states'][6];t=z['states'][7]
            assert v['label']=='RipAndTear'and int(v['state'][3])==7 and int(v['state'][4])==29
            assert 4*v['weight']==3*v['den'] and list(map(int,t['state'][3:5]))==[0,22]
            assert int(t['state'][47])==1 and int(t['state'][16])==5
        for k in (r['room'],'all'):
            stats[k,'complete']+=1;stats[k,'loss']+=paid;stats[k,'deaths']+=z['dead']
            counts[k,r['stage'],'completed']+=1
        totals.update({n:int(b[n])for n in 'loss actions quotes other rolls open cut auto choices edges fast'.split()})
        evidence[tag]=dict(cold=b['cold'],pair=hashfile(Z4s/f'run/{rank}.gz'))
    assert offset==len(allq)
    for v in rows('RELEASE'):
        for n in ('menu','completed'):assert counts[v['room'],v['source'],n]==int(v[n])
    for v in rows('SCOPE'):
        for n in ('prior','menu','complete','loss','deaths'):assert stats[v['room'],n]==int(v[n])
    perfs=read(Z4s/'perf.gz')['tests']
    for v in rows('COST'):
        if v['metric']!='total_cpu':continue
        def cpu(arm):
            return sum((r['cpu']+r.get('physical',0))/r['reps'] for r in perfs if r['measure']==v['piece']and r['arm']==arm)
        assert abs(cpu('new')/cpu('old')-float(v['ratio']))<1e-8
    print('verified',len(scope),len(evidence),totals)
    return dict(files=src4s(),lock=hashfile(Z4s/'lock.json'),csv={p.name:hashfile(p)for p in D4s.glob('*.csv')},
        evidence=evidence,totals=totals,checked={p:hashfile(Z4s/p)for p in ('perf.gz','cleanup.json','clean.json','disposable.json')})
if __name__=='__main__':
    v=review()
    if (D4s/'REVIEW.json').exists():assert read(D4s/'REVIEW.json')==v
    else:put4s(D4s/'REVIEW.json',v)
