"""Read-only accounting. Default-deny all unclassified items. No disposal entry point."""
from s3scan import *
import csv,hashlib,itertools
G=root/'GRM-1'
GP=log/'grm-1/main'
PP=log/'combat-por-1-night/run01'
OLD=REPO/'experiments/storage-2/results'
TAGS=('scout','duel','separate','pricing','curve','field','crossL','aim','crossD','scale','factor','ablate')
NEVER={'L'} # retain all control originals
def rows(p):
    with open(p,encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def relative(p):return p.relative_to(root).as_posix()
def hjson(x):return hashlib.sha256(orjson.dumps(x,option=orjson.OPT_SORT_KEYS)).hexdigest()
def guardlist():
    past=get(Z/'protected.json.gz')
    p={k.casefold() for key in ('paid','previous','tracked','recovery','F') for k in past[key]}
    for a,k in [('ct-keep.gz','protected'),('queue.json.gz','active_files'),('deployment-weights.gz','files')]:
        p.update(s.casefold()for s in get(Z/a)[k])
    for f in [log/x/'run01/identity.json' for x in ('combat-por-1-night','combat-por-2','combat-deep-1','combat-por-3','combat-target-diag-1','outer-perf-1','outer-data-1')]:
        t=get(f).get('pins',{})
        if isinstance(t,dict):p.update(k.casefold() for k in t)
    return p
def legacy():
    x=rows(OLD/'legacy.csv')
    prev=get(Z/'protected.json.gz')['previous']
    assert len(x)==161 and sorted(r['relative']for r in x)==get(Z/'retained.gz')['old_exclusions']
    for r in x:
        f=Z/'console'/('%05d-receipt.gz'%int(r['batch']))
        assert prev[r['relative']]==r['sha256'] and sha(f)==r['receipt_sha256']
        assert not os.path.lexists(long(root/r['relative']))
    c=rows(OLD/'experiments.csv');assert all(int(r['baseline_bytes'])==int(r['retained_baseline_bytes'])+int(r['removed_bytes']) for r in c)
    x=get(OLD/'receipt.json');assert sum(int(r['removed_bytes']) for r in c)==x['gross']
    return {r['unit']:int(r['retained_baseline_bytes']) for r in c}
def grm():
    seal1=get(G/'SEAL.json');manifest=G/'MANIFEST.json.gz'
    assert seal1['manifest']==sha(manifest)=='b36a15f55d6c492389775146cfe6b43638499335cd36748e9c882c305da78c68'
    m=get(manifest)
    for k in ('frozen.json','deployment_lock.json','tables/wall_pairs.csv','tables/valid_diag_curves.csv','tables/resume.csv'):
        assert sha(G/k)==m['local'][k][1]
    assert get(G/'deployment_lock.json')['source']==sha(G/'frozen.json')
    pairs={(x['arm'],int(x['seed']),int(x['epoch'])) for x in rows(G/'tables/wall_pairs.csv')}
    scores={(x['arm'],int(x['seed']),int(x['epoch'])) for x in rows(G/'tables/valid_diag_curves.csv')}
    keys={};ref={}
    for record in get(G/'frozen.json')['checkpoints']:
        arm,seed=record['arm'],record['seed']
        if arm not in ('Medium','Fixed','Tiny'):continue
        assert len(record['records'])==41
        for e,s in enumerate(record['records']):
            k=f'runs/{arm}-{seed}/{e:02}'
            f=GP/(k+'.json')
            assert sha(f)==s==m['external'][k+'.json'][1]
            v=get(f);a=v['meta'];t=(arm,seed,e);assert t==(a['arm'],a['seed'],a['epoch'])
            p=k+'.pt';n,h=m['external'][p]
            assert v['pt']==h and t in scores
            dest=relative(GP/p)
            # protect starts, milestones, cross-arm match points, curriculum/controller and tail
            if e<=2 or e>=39 or e%4==0 or e%5==0 or t in pairs or a['review'] is not None:
                ref[dest]=[n,h]
            else:keys[dest]=[n,h,'grm',list(t)]
    return keys,ref
def por_keepers():
    used=set()
    for k in ('early','earlyFight','worlds','duels','samples'):
        path=PP/'cold'/k/'done.json'
        for a in get(path)['rows']:used.add(a['seed'])
    used.update(x['seed']for x in get(REPO/'docs/combat-por-1-night/incidents.json'))
    def harvest(x):
        if isinstance(x,dict):
            for k,v in x.items():
                if k in ('seed','world','s') and type(v)==int:used.add(v)
                else:harvest(v)
        elif isinstance(x,list):
            for v in x:harvest(v)
    harvest(get(REPO/'docs/combat-por-1-night/cases.json'))
    for tag in TAGS:
        g=PP/'runs'/tag
        for r in get(g/'data.gz'):
            if not r['ok'] or any(not a['ok'] or a['status'] not in ('BattleDeath','BattleVictory','Death','Boss2Clear') or a.get('bad',0) for a in r.get('duels',[r])):used.add(r['seed'])
    return used
def por():
    q=get(PP/'closed.json')
    assert q==get(REPO/'docs/combat-por-1-night/closed.json') and q['state']=='CLOSED' and q['status']=='complete'
    f=PP/'inventory.json.gz';assert q['inventory']['hash']==sha(f)
    idx={k:[n,h]for k,n,h in get(f)}
    used=por_keepers()
    def fetch(k):
        p=PP/k
        assert idx[k]==[p.stat().st_size,sha(p)]
        return get(p)
    keys={};ref={}
    for tag in TAGS:
        cfg=fetch(f'plans/{tag}.json')
        assert cfg['role']=='dev' and cfg['tag']==tag
        k=f'runs/{tag}/data.gz';job=fetch(f'runs/{tag}/done.json')
        checked=fetch(f'review/{tag}/done.json');b=fetch(k)
        assert checked['link']==job['hash']==idx[k][1] and len(b)==job['tickets']
        assert len(b)==len(cfg['arms'])*len(cfg['seeds'])
        # Retain failures and representatives of each arm including extrema.
        protect=set(used)
        for arm in cfg['arms']:
            x=[z for v in b if v['arm']==arm and v['ok'] for z in v.get('duels',[v]) if z['ok']]
            for score in ('steps','hp','roots','potions'):
                y=sorted(x,key=lambda r:r[score])
                protect.update(v['seed'] for v in y[:1]+y[-1:])
            for status in ('Death','Boss2Clear','BattleVictory','BattleDeath'):
                z=[v for v in x if v['status']==status]
                protect.update(v['seed'] for v in z[:2])
        for r in b:
            if not r['ok']:continue
            arm,s,aid=r['arm'],r['seed'],r['id'];a=r['artifact']
            u=f'runs/{tag}/raw/{arm}/{s}.gz'
            assert a['path']==f'raw/{arm}/{s}.gz' and cfg['seeds'][aid]==s and arm in cfg['arms']
            assert idx[u]==[a['size'],a['hash']]
            name=relative(PP/u)
            if tag in ('scout','field') or s in protect or arm in NEVER or r.get('bad',0):
                ref[name]=idx[u]
            else:keys[name]=[*idx[u],'por',[tag,arm,s,aid,[[z['status'],z['hp'],z['win'],z['potions'],z['steps'],z['tape'],z['fights']]for z in r.get('duels',[r])]]]
    return keys,ref
def summarize():
    ensure()
    old=legacy();ban=guardlist()
    g,k=grm();p,r=por()
    deny=set(ban)|{x.casefold() for x in itertools.chain(k,r)}
    source={**p,**g}
    assert not (set(k)|set(r))&set(source)
    group={};aliases=defaultdict(list);cand={};fail=[];found=set();c=Counter();tot=Counter();seen=set()
    for name,f in parts('begin'):
        for v in stream(f):
            nm,drive,uid,links,size,alloc,flags=v[:7]
            unit='/'.join(nm.split('/')[:3]);a=group.setdefault(unit,[0,0,0,0])
            a[0]+=1
            assert drive=='6602bf33'
            if links!=1:aliases[uid].append(nm)
            if uid in seen:assert links>1;continue
            seen.add(uid);a[1]+=alloc
            if nm not in source:continue
            found.add(nm)
            meta=source[nm];role=meta[2]
            if nm.casefold() in deny or links!=1 or size!=meta[0] or flags&~8224 or not alloc>=size>0:
                fail.append(nm);continue
            a[2]+=1;a[3]+=alloc
            cand[nm]=[v,*meta[1:]]
            tot[role]+=alloc;c[role]+=1
    assert set(source)==found and not get(S/'begin.json')['errors']
    for n,row in group.items():row.append(old.get(n))
    v=dict(rows=group,aliases=aliases,physical=sum(a[1] for a in group.values()),class_upper=tot,n=c,
      old=sum(old[k] for k in group if k in old),added_units=sum(a[1]for a in group.values()if a[4] is None),
      guardCount=len(ban),guardHash=hjson(sorted(ban)),fail=fail,kept=[len(k),len(r)],time=now(),free=free(),baseline=sha(S/'begin.json'))
    print({k:x for k,x in v.items()if k not in ['rows','aliases','fail']},'aliases',len(aliases),'exceptions',len(fail),flush=True)
    seal(S/'possible.gz',cand);seal(S/'witness.gz',{**k,**r});seal(S/'classification.json',v)
if __name__=='__main__':summarize()
