"""Native replay in new processes, including donors and all transfer decisions."""
from rp_arena_si import *
import rp_cascade1 as cascade,review1 as rv
from review1 import check_quotes,paths,tags,paired
rv.key=key
def init():
    global watch
    rv.init();watch=rv.watch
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
        outcomes.append(dict(name=n,room=g,enc=row['enc'],seed=s,maximum=before['max'],
           low=int(any(r['hp']<=before['max']*.25 for r in tr['rows'])),entry=f['entry'],hp=f['hp'],win=int(f['win']),
           first=w['tape'][0] if w['tape'] else None,tape=sig(w['tape']),root=sig(base),drinks=f['potions'],tail=revived,
           fairy=fairy,det=count,inner=nested,queries=len(logs),applied=sum(v['applied'] for v in a['info']['b_receipts']),
           options=sum(len(m['options']) for m in logs),deployed=sum(any(h in m for h in ('chosen','chance_override')) for m in logs),
           offered=offered,used=used,played=played,C=len(f['cs']),cpu=a['cpu_ns']/1e9))
    assert len({z['root'] for z in outcomes})<=1
    return dict(answers=outcomes,raw=ref,issues=x['issues'],key=[s,g])

def identities(refs):
    ans={}
    for n,r in refs.items():
        if n==W:ans[n]=WEIGHT['hash'];continue
        c=arena.nv.p.torch.load(open_pin(r),weights_only=True,map_location='cpu')
        assert c['name']==n and c['step']>0
        ans[n]=c['hash']
    return ans
def independent(role,names,n):
    by=defaultdict(dict);src=obj(Z/role/'trips.json.gz')
    for s,ref,eligible,ok in src['parents']:
        for i,room,start,enc in eligible:
            assert ok
            priority=key('confirm',room,s,start)
            if s in by[room] and by[room][s][0]<priority:continue
            by[room][s]=(priority,dict(j=i,seed=s,parent=ref,room=room,enc=enc,start=start,order=sorted(names,key=lambda v:key('order',room,s,v))))
    n=min(n,*[len(by[r]) for r in TIERS]);rows=[]
    for r in TIERS:
        rows.extend(by[r][s][1] for s in sorted(by[r],key=lambda s:key('confirm',r,s))[:n])
    return sorted(rows,key=lambda t:key('dispatch',t['room'],t['seed']))
def audit(role,g):
    phase=panel(role,g);p=Z/phase
    y=read(p/'arena.json');cfg=load(y['design']);refs=versions(role,g)
    assert cfg['models']==refs and cfg['donors']==pin(Z/role/'trips.json.gz')
    seq=independent(role,refs,cfg['target'])
    assert seq==load(cfg['slate'])
    signed=identities(refs)
    out,t=runpool([(row,r,signed) for row,r in zip(seq,y['raw'],strict=True)],inspect,init,(),workers=7,batch=32)
    print(put(p/'audit.json.gz',dict(rows=out,n=y['n'],source=pin(p/'arena.json'),hashes=signed,**t)))
def examine(t):
    role,s,ref,listed,ok,hashes=t
    kind='natural' if hashes else 'donor'
    v=cascade.cold((kind,s,ref))
    if not ok:
        assert not listed and v['error']==ref
        return dict(cold=v,issue=load(ref)['failure'],seed=s)
    if hashes:
        report=rv.whole((s,ref,hashes))
    else:
        import rp_collect,rp_eligibility
        x=load(ref);assert s==x['seed'] and x['task']==[role,'donor',s,['P0']]
        rec=x['record'];a=rec['data'];w=a['world'];report=rv.journey(a,'P0',s)
        if x['ok']:
            rp_collect.same(w,paired.TRACE.run(s,w['tape']))
            assert report['status'] in ('Death','Boss2Clear')
        else:
            z,stop=rp_eligibility.recover(x,paired.TRACE);assert stop==x['truncated'] and z==listed
            report['truncated']=stop
        assert listed==[[i,r['room'],r['start'],r['encounter']] for i,r in enumerate(rec['entries'])]
        for i,r in enumerate(rec['entries']):
            assert r['job']['prefix']==w['tape'][:r['start']] and r['job']['seed']==s
            assert any(t['entry']==r['public'] and t['step']==r['start'] for t in w['ov_fights'])
        report['cpu']=x['cpu_ns']/1e9
    report['cold']=v
    return report
def trips(role):
    src=Z/role/'trips.json.gz';x=obj(src);t=load(x['order'])
    refs=versions(role) if role in ('whole','demo') else {}
    assert refs==t['refs'] and [s for s,*_ in x['parents']]==ids()[role][:x['n']]
    hashes=identities(refs)
    tasks=[(role,s,ref,k,ok,hashes) for s,ref,k,ok in x['parents']]
    out,perf=runpool(tasks,examine,init,(),workers=7,batch=32)
    print(put(Z/role/'verified.json.gz',dict(source=pin(src),rows=out,n=x['n'],hashes=hashes,**perf)))
if __name__=='__main__':
    r=sys.argv[1]
    if sys.argv[-1]=='trips':trips(r)
    else:audit(r,int(sys.argv[2]) if len(sys.argv)>2 else 0)
