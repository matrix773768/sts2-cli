"""Read-only provenance, fresh DEV sampling from raw string pairs, no outcomes."""
from envtree import *
def blocked(r):
    return 'ExpectAFight' in r['cards'] and ('PowerPotion' in r['pots'] or 'HellraiserCard' in r['cards'])
def training():
    return history('real/source.gz')['rows']
def audit():
    guard()
    assert pin(PREV/'closed.json')=='5383a1942835186180d9bdd095bcee63e652d299a4e160e6a353d41d2941283b'
    c=history('closed.json')
    assert pin(G1)==G1HASH and G1.read_bytes()[:5]==b'NN2PC' and G1.stat().st_size==51905
    for loc,group,names in [(P2,'code',c['code']),(PREV,'private',['real/source.gz','dev.gz','r2/full.exe','enhancedNet/PC.bin','r2/experiment.rs'])]:
        for name in names: assert pin(loc/name)==c[group][name][1],name
    assert pin(Z3/'closed.json')==C3
    c=get(Z3/'closed.json')
    for loc,group in [(Z3,'private'),(P3,'code'),(ROOT/'docs/combat-nnue-3','docs')]:
        for name,(size,h) in c[group].items():
            assert (loc/name).stat().st_size==size and digest(loc/name)==h,name
    for name,h in c['inputs'].items(): assert digest(ROOT.parent/name)==h,name
    assert digest(Z4/'closed.json')==C4 and digest(Z4/'pool.gz')==get(Z4/'closed.json')['private']['pool.gz'][1]
    past=get(Z4/'pool.gz')
    past3=get(Z3/'pool.gz')
    ref=subprocess.check_output([sys.executable,'-B',HOME/'tree_ref.py','--opt-csv',ROOT/'docs/combat-solve-10/OPT.csv'])
    assert ref.decode().splitlines()==(OUT/'kit/checked.txt').read_text().splitlines()
    save('reference.txt',ref)
    toy=subprocess.check_output([sys.executable,'-B',HOME/'tree_ref.py','--tree',HOME/'example.json','--depth','2'])
    assert toy.decode().splitlines()[1:4]==toy.decode().splitlines()[-3:]
    save('toy.txt',toy)
    t=base()
    view=t.access.load_dev()
    roles=t.read(LOG/t.access.NIGHT/'roles.gz')
    assert len(roles['do_not_open'])==4864 and len(view)==8192
    deny={str(a) for grp in roles.values() for row in grp for a in row[2:]}
    sys.path.insert(1,str(HOME.parent/'combat-solve-8'))
    import gates8
    worlds={}
    aliases=set()
    train=training()
    for r in train:
        assert r['entry']==sha(raw(['train12j',r['seed'],r['offset']])) and not blocked(r)
        assert len(r['state'])==387 and r['state'][124]==0
        m=r['master']
        k=number('world-split',m)%20
        assert r['split']==(0 if k>=4 else 1 if k>=2 else 2)
        if m not in worlds:
            ident=gates8.identity(r['seed'])
            assert ident['master']==m
            ids=set(map(str,(r['seed'],m,ident['low32'])))
            assert len(ids)==3 and not ids&(deny|aliases)
            aliases.update(ids)
        assert worlds.setdefault(m,(r['split'],r['seed']))==(r['split'],r['seed'])
    cnt=Counter(k for k,_ in worlds.values())
    assert [cnt[i] for i in range(3)]==[3121,382,372]
    dev=history('dev.gz')
    rows={r['rank']:r for r in t.authorized()}
    for r in rows.values():t.access.require_dev(view,r['entry'],r['donor'])
    scope=t.csvread(t.D/'SCOPE.csv')
    assert pin(t.D/'SCOPE.csv')==t.read(t.D/'DOMAIN.json')['data']
    off={'5786','24978','24986'}
    taken=set(dev['excluded'])|{t.donor(rows[i]) for i in dev['frame']}|t.owners()
    assert all(x['donor'] in taken for s in dev['groups'].values() for x in s)
    taken.update(past['excluded'])
    taken.update(t.donor(rows[i]) for i in past['frame'])
    for x in scope:
        assert t.donor(rows[x['rank']])==x['donor']
        if x['prior']=='1' or x['held']=='1' or x['rank'] in off:taken.add(x['donor'])
    for lab in ['combat-solve-9','combat-solve-10','combat-tail-lab','combat-nnue-1','combat-nnue-2','combat-nnue-3','combat-nnue-4']:
        for f in (ROOT/'docs'/lab).glob('*.csv'):
            for x in t.csvread(f):
                if x.get('rank') in rows:taken.add(t.donor(rows[x['rank']]))
        for f in (ROOT/'docs'/lab).glob('*LOCK.json'):
            taken.update(q['donor'] for q in read(f).get('sample',[]))
    excluded=sorted(taken)
    usable={v['rank'] for v in scope if v['menu']=='1' and v['rank'] not in off}
    eligible=[r for rank,r in rows.items() if rank in usable and t.donor(r) not in taken and not blocked(r)]
    bins=defaultdict(list)
    for r in eligible:bins[r['room'],r['enc']].append(r)
    order=[]
    for j in range(4):
        for (room,enemy),group in sorted(bins.items(),key=lambda x:number('treeStrata',x[0])):
            if j>=(4 if room=='Normal' else 3):continue
            left=[r for r in group if t.donor(r) not in taken]
            if left:
                r=min(left,key=lambda x:number('treeFresh',j,t.key(x)))
                taken.add(t.donor(r))
                order.append(r['rank'])
    print('worlds',cnt,'excluded',len(excluded),'fresh',len({t.donor(r) for r in eligible}),'frame',len(order),flush=True)
    assert not off.intersection(order)
    result=[]
    full={r['public'] for r in train}
    compact={sha(raw([r['code'],r['state']])) for r in train}
    compact.update(sha(raw([r['code'],r['state']])) for r in past['rows']+past3['rows']+sum(dev['groups'].values(),[]))
    full.update(rows[i]['public'] for i in past['frame']+past3['frame']+dev['frame'])
    for r,q,_ in t.verify_all(set(order)):
        t.access.require_dev(view,r['entry'],r['donor'])
        assert q.x[121]==q.init[124]
        if q.x[121]:continue
        result.append(dict(**t.info([r])[0],code=list(q.code),state=list(q.init),cards=r['cards'],pots=r['pots'],
            public_alias=r['public'] in full,compact_alias=sha(raw([q.code,q.init])) in compact))
    result.sort(key=lambda v:order.index(v['rank']))
    assert len(result)==len({r['donor'] for r in result})
    meta=dict(train=cnt,entries=len(train),input=pin(PREV/'real/source.gz'),g1=pin(G1),fresh=len({t.donor(r) for r in eligible}),
        excluded=excluded,frame=order,rows=result,access=pin(Path(t.access.__file__)),scope=pin(t.D/'SCOPE.csv'))
    save('pool.gz',meta)
    old={'21585','25569','27905','28865','22250'}
    legacy=[]
    for r,q,_ in t.verify_all(old):
        t.access.require_dev(view,r['entry'],r['donor'])
        assert r['rank'] in old and not blocked(r) and q.x[121]==q.init[124]==0
        legacy.append(dict(**t.info([r])[0],code=list(q.code),state=list(q.init),cards=r['cards'],pots=r['pots']))
    print('diagnostics',[r['rank'] for r in legacy])
    save('old.gz',legacy)
    print('admitted',Counter(r['room'] for r in result),Counter((r['public_alias'],r['compact_alias']) for r in result))
if __name__=='__main__':audit()
