"""Descriptive only. Collect the already paid evidence by locked stratum and challenge type."""
from cd2_study import *
def distribution(pairs,data):
    table0=read(Z/'two.json');a=load(table0['assignments']);rows=[];hard=[];stamp=Counter()
    for k in ('R','T'):
        for i,c in enumerate(table0['cells']):
            selected=[p for p,v in zip(pairs,a,strict=True) if v[k]['cell']==i]
            duo=[p[k] for p in selected];outcomes=Counter(e['kind'] for e in duo)
            assert all(e['boss']==c['boss'] and c['side'] in (-1,e['side']) for e in duo)
            flat=[data[u] for e in duo for u in e['units']];n=len(duo)
            hits=sum(e['hit'] for e in duo);cost=sum(x['paid'] for x in flat)
            rows.append(dict(policy=k,cell=i,**c,original=table0['original'][k][i],mean_prob=mean(v[k]['prob'][i] for v in a),
                missing=sum(not v['n'][i] for v in a),n=n,LL=outcomes['LL'],mixed=outcomes['mixed'],WW=outcomes['WW'],
                unknown=outcomes['unknown'],hit=hits,per1000=ratio(1000*hits,n),cpu=cost,hour=ratio(3600*hits,cost),
                wins=sum(e['wins'] for e in duo),hand_same=sum(e['hand_same'] or 0 for e in duo),
                effect=sum(x['metrics']['union']['hit'] for x in flat if x['status']=='FULL')))
    for p in pairs:
        for env in sorted({p[k]['env'] for k in ('R','T')}):
            owner=[k for k in ('R','T') if p[k]['env']==env]
            r=p[owner[0]];rows2=[data[u] for u in r['units']]
            for row in rows2:
                if row['status']=='FULL':stamp[row['unit']]+=1
            if r['kind']!='LL':continue
            bothC=all(r['C'])
            dual=sorted({(x['unit'],o['step']) for x in rows2 for o in x['opps'] if o['dual']})
            strict=[x['unit'] for x in rows2 if x['metrics']['union']['hit']]
            rival=p['R' if owner[0]=='T' else 'T']
            hard.append(dict(i=p['i'],group=p['group'],env=env,arms=owner,boss=r['boss'],side=r['side'],h=r['h'],
                replay=r['units'],both_C=bothC,C=r['C'],paired=dual,strict=strict,other=rival['kind'] if len(owner)==1 else None))
    assert all(v==1 for v in stamp.values())
    assert len(stamp)==sum(x['stage']=='two' and x['status']=='FULL' for x in data.values())
    emit('difficulty.json.gz',hard);table('cells.csv',rows)
    return dict(LL=len(hard),builds=len({x['h'] for x in hard}),both=sum(x['both_C'] for x in hard),
        dual=sum(bool(x['paired']) for x in hard),strict=sum(bool(x['strict']) for x in hard),
        strict_dual=sum(bool(x['strict'] and x['paired'] and x['both_C']) for x in hard),
        changed_mixed=sum(x['other']=='mixed' for x in hard),changed_WW=sum(x['other']=='WW' for x in hard))
def main():
    safe(True);gc.disable()
    audit=read(L/'review.json');assert audit['verified']
    data=reader();panels,pairs=panelize(data)
    hard=distribution(pairs,data);out=[];freq=[];end=[];resources=[]
    panels['physical']=[*data.values()]
    panels['two_physical']=[r for r in data.values() if r['stage']=='two']
    for panel,rs in panels.items():
        if panel!='physical' and panel.count('_')>1:continue
        valid=[x for x in rs if x['status']=='FULL']
        resources.append(dict(panel=panel,n=len(rs),full=len(valid),alive=sum(v['win'] for v in valid),zero=sum(v['C']==0 for v in valid),
            auto=sum(v['auto_open']>0 for v in valid),auto_events=sum(v['auto_open'] for v in valid),
            modified_HP=sum(v['entry']!=v['hp_pre'] for v in valid),same_order=len({v['ordered'] for v in valid}),
            cardsets=len({v['h'] for v in valid}),roots=sum(v['roots'] for v in valid),C=sum(v['C'] for v in valid)))
        for tag in TAGS:
            evid=[(x,e) for x in valid for e in x['events'] if e['state']=='strict' and tag in (e['tag'],'union')]
            end.append(dict(panel=panel,tag=tag,effects=len(evid),events_with_post=sum(bool(e['post']) for x,e in evid),
                terminal_events=sum(e['ends_now'] for x,e in evid),
                terminal_battles=len({x['unit'] for x,e in evid if e['ends_now']}),
                terminal_win=len({x['unit'] for x,e in evid if e['ends_now'] and x['win']}),
                strict_earlier_C=sum(v['metrics'][tag]['prior_end'] for v in valid)))
            if tag=='union':continue
            for name in base()['rules'][tag][1]:
                chosen=[(x,e) for x,e in evid if e['use']==name]
                post={x['unit'] for x,e in chosen if e['post']}
                freq.append(dict(panel=panel,tag=tag,use=name,events=len(chosen),strict=len({x['unit'] for x,e in chosen}),
                     post=len(post),builds=len({data[u]['h'] for u in post}),wins=sum(data[u]['win'] for u in post),
                     C=len({(x['unit'],j) for x,e in chosen for j in e['post']})))
            for key in ('pair','both_hand','both_legal','same_turn','same_step','same_path','dual_same_root','both_manual',
                        'both_permanent','strict','hit','visible','broad'):
                members=[r for r in valid if r['metrics'][tag][key]]
                out.append(dict(panel=panel,tag=tag,criterion=key,n=len(valid),battles=len(members),
                    builds=len({r['h'] for r in members}),winners=sum(r['win'] for r in members)))
    table('exposure.csv',out);table('effectors.csv',freq);table('terminal.csv',end);table('physical.csv',resources)
    counts=Counter(v['issue'] for v in data.values() if v['status']!='FULL')
    unresolved=[]
    for row in data.values():
        if row['status']=='FULL':continue
        x=load(row['bundle']);ans=x.get('answer',x.get('partial',{}))
        bad=[dict(step=q['step'],status=s.get('status'),fields=s.get('rejected_public_fields'),verified=s.get('verified'))
             for q in ans.get('info',{}).get('b_receipts',[]) for s in q['samples'] if not s.get('verified')]
        candidate=[p for p in pairs if any(row['unit'] in p[k]['units'] for k in ('R','T'))]
        assert row.get('win')==row.get('hp')==None
        unresolved.append(dict(unit=row['unit'],panel=row['stage'],cause=row['issue'],assigned=row['i'],room=row['enc'],
            paid=row['paid'],source=row['bundle'],mismatch=bad,win=None,hp=None,paired=candidate))
    emit('exceptions.json',unresolved)
    assert len(data)==audit['n']
    assert audit['zero_slam']==audit['counts'].get('slam_at_zero',0)
    choices=[]
    for s in load(read(L/'slam.json')['data']):
        assert s['at'][0]>=0 and s['root']!=None or not s['bound']
        choices.append(dict(unit=s['unit'],t=s['root'],step=s['at'][0],offset=s['at'][1],category=s['label'],bound=s['bound'],
            gain=len(s['admitted']),supply=sum(x['supply'] for x in s['admitted']),
            reveal=len(s['supply_at_reveal']),after=s['next_C'],damage=s['damage'],secondary=len(s['post_events']),winner=s['win']))
    table('slams.csv',choices)
    summary=dict(review=sha(L/'review.json'),hard=hard,unresolved=counts,verified=True,
        issued=len(data),slams=len(choices),assets={p.name:sha(p) for p in L.iterdir() if p.is_file()})
    emit('details.json',summary);print(hard,counts,len(choices))
if __name__=='__main__':main()
