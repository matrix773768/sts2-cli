"""Independent reader of the root-cut receipts. No generator, policy or measures imports.
Check pathwise denominator and verify state identity witnesses, when collected, separately."""
from nbase import *
import math
def check_record(a,z,x):
    w=a['world'];r=a['result'];o=w['search_log']
    assert len(o)==1 and w['status']=='NightRoot' and w['tape']==x['force'] and a['verification']=='prefix-cut'
    o=o[0]
    assert o['submission']['public']==x['pub'] and x['pub']['step']==len(x['force'])
    assert o['submission']['lead']==z['lead']
    assert o['submission']['committed']==([] if z['chosen'] is None else z['outcomes'][z['chosen']][0])
    assert z.get('witness')==o.get('witness') and z['bill']['strategy']==a['policy_ns']
    assert o['proposer']==[z['bill']['proposal'],z['bill']['cycles']]
    assert o['stats']==z['stats'] and o['count']==len(z['outcomes'])
    assert len(z['reveals'])==sum('event'in t for t in o.get('prefixes',[]))
    for k,y in enumerate(z['outcomes']):
        q=o['options'][k];end=q['end']
        assert q['actions']==y[0] and y[3]==end['hp']
        assert y[1]==('C' if not end.get('terminal') else 'death'if end['hp']<=0 else 'win')
        if len(z['outcomes'])>=2:assert y[2]==o['scores'][k]
        assert y[5]==(k in o.get('nplan',{}).get('pure',[]))
def review(tag,label='main'):
    d=T/'roots'/tag;out=d/label;h=read(d/'lock.json');cost=read(d/'done.gz')
    assert fh(d/'roster.gz')==h['roster'] and fh(d/'lock.json')==cost['lock']
    rows=read(d/'roster.gz');counts=defaultdict(Counter);witness=defaultdict(Counter)
    data=read(out/'roots.gz');summary=read(out/'groups.gz');ledger=read(out/'summary.json')
    assert ledger['manifest']==fh(d/'done.gz')
    assert len(rows)==h['size']==len(cost['files'])
    assert len(set((r['master'],r['j'])for r in rows))==len(rows)
    sealed={q[3]for q in read(T/'roles.gz')['late_roots_only']}
    logs=[];skip=[];pos=0;disagree=0
    for i,item in enumerate(rows):
        assert (item['master'] in sealed)==(h['source']=='late')
        f=d/'items'/f'{i//128:04d}'/f'{i}.gz'
        assert fh(f)==cost['files'][str(i)][0]
        row=read(f);assert row['ticket']==sig(item) and row['id']==i and row['enc']==item['enc']
        if row['force'] is None:skip.append(i);continue
        assert row['pub']['step']==len(row['force'])
        arms=row['data'];order=h['order']
        assert sorted(order)==sorted(arms)==sorted(row['order'])
        assert [arms[k]['bill']['strategy']for k in row['order']]==cost['files'][str(i)][2]
        wp=arms['W'];parent=arms['P']
        options=wp['outcomes'];used=wp['chosen']
        dest=options[used][:2]if used is not None else None
        pmatch=any(k[:2]==dest for k in parent['outcomes'])
        live=any(k[1]=='win'for k in options)
        points=[r[2]for r in options if r[1]=='C'and r[2]is not None]
        captures={tuple(x[0]) for x in options if x[1]=='C'and x[2]is not None and x[2]+.5>=max(points)}
        has_link='witness'in wp
        ref=wp['witness'][used] if has_link and used is not None else None
        hasref=ref is not None and ref in parent['witness']
        for k in order:
            a=arms[k];v=a['outcomes'];m=data[k][pos]
            assert a['position']==sig(row['pub']) and m['world']==item['master']and m['id']==i
            assert 0<=a['stats']['steps']<=h['cfg'][k]['cap'] and m['rank']==row['order'].index(k)
            if i<h['detail']:
                z=d/'full'/f'{i}-{k}.gz';check_record(read(z),a,row);logs.append([z.name,fh(z)])
            direct=any(t[:2]==dest for t in v)
            wins=any(t[1]=='win' for t in v)
            near=sum(tuple(t[0]) in captures and t[1]=='C'for t in v)
            price=a['bill']
            z=dict(roots=1,target=used is not None,exclusive=used is not None and not pmatch,hit=direct,found=direct and not pmatch,
                   lost=pmatch and not direct,had=pmatch,w_win=live,win=wins,lose_win=live and not wins,gain_win=wins and not live,
                   has_c=len(points)>0,near_any=near>0,near_size=len(captures),near_cover=near,
                   proposal=price['proposal'],cost=price['strategy'],crows=price['crows'],cycles=price['cycles'],
                   steps=a['stats']['steps'],invalid=a['stats']['invalid'],committed=a['chosen'] is not None,
                   pure_hit=any(t[:2]==dest and t[5]for t in v),exposed=bool(wp['reveals']),
                   paths=len(wp['reveals']),recalled=len({(tuple(u[0]),u[1])for u in a['reveals']}&{(tuple(u[0]),u[1])for u in wp['reveals']}))
            assert all(m[t]==val for t,val in z.items()),(i,k,[(t,m[t],val) for t,val in z.items()if m[t]!=val])
            counts[k].update(z)
            if has_link:
                same=ref is not None and ref in a['witness']
                # A distinct path may only be credited under identical, derived CombatState::eq.
                # Never upgrade terminal equivalence. Record any same-path / different-state anomaly.
                if direct and ref is not None and not same:disagree+=1
                witness[k].update(dict(roots=1,reference_C=int(ref is not None),exact_C=int(direct and ref is not None),
                    eq_C=int(same),equivalent_only=int(same and not direct),exclusive_C=int(ref is not None and not hasref),
                    recovered_C=int(same and not hasref),lost_C=int(hasref and not same)))
        pos+=1
    assert skip==ledger['skip'] and pos+len(skip)==len(rows)
    for k in h['order']:
        assert len(data[k])==pos
        assert all(z==summary[k]['all'][t]for t,z in counts[k].items())
    receipt=dict(counts=counts,links=witness,disagreement=disagree,full_raw=logs,proof=fh(d/'done.gz'),
              summary=fh(out/'groups.gz'),rows=fh(out/'roots.gz'),skip=skip,readback=fh(Path(__file__)))
    put(out/'second.gz',receipt)
    print(tag,pos,'raw',len(logs),'skip',len(skip),'conflict',disagree,'W-only',counts['P']['exclusive'],
             'P equivalence',witness.get('P'),flush=True)
if __name__=='__main__':
    for name in sys.argv[1:]:review(name)
