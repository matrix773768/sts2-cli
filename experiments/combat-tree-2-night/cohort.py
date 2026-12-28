"""Pre-draw manifests and diagnostic denominators. No suffixes or outcome queries."""
from tnenv import *
import re
def fresh(ids=range(32)):
    return {r['key']:r for i in ids for r in get(f'acquired/{i}.gz')['rows']}
def hard():
    reg=pin(OUT/'registry.json')
    root=LOG/'combat-por-2/run01/build/guarded/simulation/crates'
    code=(root/'sts2-core/src/run_room_gen.rs').read_text('utf8')
    enc=re.findall(r'GenEnc \{ id: "([A-Z_]+_(?:ELITE|BOSS))",',code)[:12]
    assert len(set(enc))==12 and enc[0]=='BYGONE_EFFIGY_ELITE' and enc[-1]=='WATERFALL_GIANT_BOSS'
    v=fresh()
    assert set(enc)=={r['prefix']['enc'] for r in v.values()}
    assert len(v)==91 and len(set(r['donor'] for r in v.values()))==32
    files={}
    for i in range(32):
        assert get(f'acquired/{i}.gz')['registry']==reg
        files[i]=pin(OUT/f'acquired/{i}.gz')
    records=[]
    for key,row in v.items():
        p=row['prefix'];f=row['frame'];b=f['board']
        assert p['act']==1 and p['room'] in ('Elite','Boss') and f['enc'][:2]==[p['enc'],p['room']] and b['turn']==1
        records.append(dict(key=key,donor=row['donor'],room=p['room'],enc=p['enc'],floor=p['floor'],public=row['public'],
                   hp=b['hp'],deck=len(f['deck']),potions=len(b['potions']),enemies=len(b['enemies'])))
    table('HARD.csv',records)
    m=dict(ids=enc,files=files,register=reg,openings=pin(DOC/'HARD.csv'),policy='KERNEL-2 W-safe 192, FULL donor only. Act 1 all elite and boss entries 0..31 inclusive. DEV.',when=time.time())
    print(save('hard.json',m),Counter(r['room'] for r in records))
def ordinary():
    t=base()
    from source import training,blocked
    view=t.access.load_dev()
    oldp=old('pool.gz')
    scope=t.csvread(t.D/'SCOPE.csv')
    eligibility=t.csvread(t.D/'ELIGIBILITY.csv')
    assert pin(t.D/'SCOPE.csv')==oldp['scope'] and pin(Path(t.access.__file__))==oldp['access']
    off={'5786','24978','24986'}
    index={r['rank']:r for r in t.authorized()}
    admitted=set()
    tallies=Counter()
    reasons=defaultdict(Counter)
    reject=[]
    for z,y in zip(scope,eligibility,strict=True):
        k=z['rank'];r=index[k]
        assert k==y['rank'] and z['donor']==t.donor(r)
        t.access.require_dev(view,r['entry'],r['donor'])
        group=z['room']
        if y['decision']=='keep':
            assert k not in off and not blocked(r)
            admitted.add(k)
            tallies[group]+=1
        else:
            b=set(z['issues'].split('|'))-{''}
            if k in off:b={'withdrawn'}
            assert b,(k,z)
            for n in b:
                reasons[n][group]+=1
                if len(b)==1:reasons[n][group+'_only']+=1
            reject.append(dict(rank=k,room=group,area=z['area'],issues=sorted(b)))
    assert tallies=={'Normal':3004,'Weak':3567}
    table('BLOCKS.csv',[dict(label=k,total=sum(v[a] for a in ('Normal','Weak')),**{a:v[a] for a in ['Normal','Normal_only','Weak','Weak_only']})
             for k,v in sorted(reasons.items(),key=lambda a:(-a[1]['Normal_only'],-a[1]['Weak_only'],a[0]))])
    save('declined.gz',reject)
    print('previous',tallies,len(reject),flush=True)
    taken=set(oldp['excluded'])|{t.donor(index[k]) for k in oldp['frame']}|{r['donor'] for r in old('old.gz')}
    held=set(taken)
    bins=defaultdict(list)
    for k,r in index.items():
        if k in admitted and t.donor(r) not in taken:
            bins[r['room'],r['enc']].append(k)
    order=[]
    for j in range(9):
        for (room,enemy),keys in sorted(bins.items(),key=lambda p:number('TREE-2 sequences',j,p[0])):
            if room=='Weak' and j>=5:continue
            choices=[k for k in keys if t.donor(index[k]) not in taken]
            if choices:
                k=min(choices,key=lambda k:number('TREE-2 order',t.key(index[k]),j))
                order.append(k)
                taken.add(t.donor(index[k]))
    print('draw',len(order),len(held),Counter(index[k]['room'] for k in order),flush=True)
    past=[get(Z4/'pool.gz'),get(Z3/'pool.gz'),oldp]
    dev=history('dev.gz')
    full={r['public'] for r in training()}|{index[k]['public'] for k in sum([q['frame'] for q in past],[])+dev['frame']}
    compact={sha(raw([r['code'],r['state']])) for r in training()+sum([q['rows'] for q in past],[])+sum(dev['groups'].values(),[])+old('old.gz')}
    roots={}
    for r,g,_ in t.verify_all(set(order)):
        assert t.donor(r) not in held and r['rank'] not in off and not blocked(r)
        roots[r['rank']]=dict(**t.info([r])[0],code=list(g.code),state=list(g.init),cards=r['cards'],pots=r['pots'],public=r['public'])
    out=[];drops=Counter()
    for k in order:
        v=roots[k]
        key=sha(raw([v['code'],v['state']]))
        if v['state'][124]:drops['life']+=1
        elif key in compact:drops['compact']+=1
        elif v['public'] in full:drops['public']+=1
        else:
            compact.add(key);full.add(v['public']);out.append(v)
    assert len({r['donor'] for r in out})==len(out)
    print('new',len(out),Counter(v['room'] for v in out),drops)
    save('panel.gz',dict(items=out,drops=drops,taken=sorted(held),draw=order,scope=oldp['scope'],old=pin(Z/'pool.gz')))
if __name__=='__main__':
    for arg in sys.argv[1:]:globals()[arg]()
