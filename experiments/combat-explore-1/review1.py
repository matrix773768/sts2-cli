"""Independent comparison of recorded proof, freshly reconstructed native proof, and passive event witness."""
from rp_scan1 import check_quotes,rt
from entry1 import *
from observe import paths
import arena,paired
def init():
    global watch
    assert not os.environ.get('CD2_SLOT')
    setup({});rt.nv=arena.nv
    watch=ent.ActivePipe('witness')
def inspect(tup):
    row,ref,ids=tup
    x=load(ref);assert x['item']==row and x['order']==row['order']
    root=arena.load_entry(row);g=row['room'];s=row['seed']
    job=dict(root['job'],record=True,extended=True,audit_root_public=True,ov_record=True)
    assert len(job['prefix'])==row['start'] and job['seed']==s
    assert set(x['answers'])|set(x['issues'])==set(ids)
    outcomes=[]
    for n in x['order']:
        if n in x['issues']:continue
        a=x['answers'][n];w=a['world'];f,=w['settled'];p=a['proof'];base=w['audit_root_public']
        assert a['tensor']==ids[n] and a['version']==n and a['certified'] and p['status']=='verified'
        assert a['info']['arm']=='B2-NBC' and not a['info']['invalid'] and not a['info']['c_receipts']
        assert all(f[h]==p[h] for h in ('entry','hp','win','potions','after','cs'))
        assert f['room']==g and f['entry']==root['actual']['entry_hp'] and f['before']==root['actual']['before']
        assert f['hp']==a['summary']['Y'] and f['win']==(f['hp']>0)==(w['status']=='BattleVictory')
        assert w['status'] in ('BattleVictory','Death') and [j[2] for j in f['actions']]==p['actions']
        assert [i[1] for i in f['actions']]==w['tape']==a['info']['tape']
        before=root['public'];end=w['ov_end']
        assert w['ov_fights'][0]['entry']==before and before['deck']==base['deck']
        assert end==a['resource_proof']['end'] and a['resource_proof']['steps']==len(job['prefix'])+len(w['tape'])
        boundary,=arena.nv.LAB.boundary_proof.check([dict(seed=s,act2_replay=job['prefix']+w['tape'])])
        assert boundary==a['resource_proof']
        nested=check_quotes(job,a)
        logs=w['search_log'];count=sum('scores' in r for r in logs)
        assert count==a['lanes'].get(f'{n}/2/{g}/det',0)
        assert all(k in {f'{n}/2/{g}/det',f'{n}/2/{g}/inner'} for k in a['lanes'])
        assert all('ce1' not in r for r in logs)
        tr=watch.ask(dict(seed=s,prefix=job['prefix'],tape=w['tape'],paths={str(r['step']):paths(r) for r in logs}))
        z=tr['root'];assert tr['end']==end and z['entry']==before
        assert base==dict(board=z['opening'],menu=z['legal'],masked=z['mask'],deck=before['deck'])
        assert [[i,r['raw'],r['name']] for i,r in enumerate(tr['rows'])]==f['actions']
        assert [[i,b] for i,r in enumerate(tr['rows']) for b in r['cs']]==f['cs']
        assert sum(j[2].startswith('DrinkPotion') for j in f['actions'])==f['potions']
        def liz(q):return {k:v for k,v,active in q['native_counters']}.get('LizardTail')
        revived=int(liz(before) in (None,0) and liz(end)==1)
        fairy=before['potions'].count('FairyInABottle')-end['potions'].count('FairyInABottle')
        offered=Counter();used=Counter();played=Counter()
        def classify(c):
            if c in ('StrikeIronclad','DefendIronclad'):return [c]
            return sorted({k.split('/')[0] for k in tags(c)})
        for m in logs:
            i=m['step'];r=tr['rows'][i]
            seq=paths(m);assert len(seq)==len(r['paths'])
            j=m.get('chosen',m.get('chance_override'))
            commit=[m['actor']] if j==None else seq[j]
            assert w['tape'][i:i+len(commit)]==commit
            allcards={c[1] for route in r['paths'] if route for c in route}
            offered.update({t for c in allcards for t in classify(c)})
            selected=([c for c in r['cards'] if c[0]==m['actor']] if j==None else None)
            names=[r['hand'][k][0] for _,k in selected] if selected!=None else [c[1] for c in (r['paths'][j] or [])]
            used.update({t for c in names for t in classify(c)})
        for r in tr['rows']:
            for t in r['events']:
                if t.startswith(('manual ','auto ')):played.update(classify(t.split()[1]))
        outcomes.append(dict(name=n,room=g,enc=row['enc'],seed=s,entry=f['entry'],hp=f['hp'],win=int(f['win']),
           first=w['tape'][0] if w['tape'] else None,tape=sig(w['tape']),root=sig(base),drinks=f['potions'],tail=revived,
           fairy=fairy,det=count,inner=nested,queries=len(logs),applied=sum(v['applied'] for v in a['info']['b_receipts']),
           options=sum(len(m['options']) for m in logs),deployed=sum(any(h in m for h in ('chosen','chance_override')) for m in logs),
           offered=offered,used=used,played=played,C=len(f['cs']),cpu=a['cpu_ns']/1e9))
    assert len({z['root'] for z in outcomes})<=1
    return dict(answers=outcomes,raw=ref,issues=x['issues'],key=[s,g])
def journey(a,name,seed):
    assert valid(a,name) and seed==a['seed']
    w=a['world'];p=a['proof'];m=w['act2_milestones'];end=w['ov_end']
    hard=[v for v in w['ov_fights'] if v['entry']['act']==2 and v['room'] in TIERS]
    boss=[v for v in hard if v['room']=='Boss']
    assert bool(m['boss2'])==(a['status']=='Boss2Clear')==(w['status']=='Boss2Clear')
    assert not m['boss2'] or (len(boss)==1 and m['boss2']['step']==w['steps'])
    assert (a['status']=='Death')==p['boundary']['death']
    assert all(k in ('2/Boss','2/Elite') for k in a['scoring']['adapted'])
    if name=='P0':assert not a['scoring']['adapted']
    return dict(name=name,seed=seed,act1=int(bool(m['boss1'])),ready=int(bool(m['act2_ready'])),reached=int(bool(hard)),
       boss=int(bool(boss)),clear=int(bool(m['boss2'])),status=a['status'],hp=end['hp'],max=end['max'],gold=end['gold'],
       potions=len(end['potions']),deck=len(end['deck']),drinks=sum(f['potions'] for f in w['settled']),
       battles=len(w['settled']),**p['counts'])
def whole(tup):
    seed,ref,hashes=tup
    x=load(ref);assert x['seed']==seed
    if x['status']!='ok':return dict(seed=seed,issue=x['failure'],raw=ref)
    assert sorted(x['arms'])==sorted(hashes)
    assert x['task'][-1]==sorted(hashes,key=lambda n:key('trip',seed,n))
    totals=[]
    for name,a in x['arms'].items():
        assert a['network']==hashes[name]
        v=journey(a,name,seed);w=a['world']
        assert set(x['stop'])=={pair_check(x['arms'][W],a)} and len(x['stop'])==len(hashes)
        if v['status'] in ('Death','Boss2Clear'):
            from rp_collect import same
            same(w,paired.TRACE.run(seed,w['tape']))
        totals.append(v)
    return dict(seed=seed,raw=ref,bundle=totals,cpu=x['cpu_ns']/1e9)
