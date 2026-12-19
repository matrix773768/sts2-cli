"""Post-lock read-only decompositions of the actual menu records, no extra combat."""
from tables_or import *
def camp_effects():
    rows=[];exceptions=[];cnt=defaultdict(Counter)
    src=A/'engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/relics/shop_event.rs'
    assert 'fn listener_stone_humidifier(' in src.read_text('utf8')
    for s,k,ls in load(U/'reuse/camps.gz'):
        odd={u['step'] for u in ls if u['overflow'] is None}
        selected={}
        if odd:
            w=load(U/'confirm'/f'{s}-{k}.gz')['world']
            selected={r['step']:r for r in w['rows'] if r['step'] in odd}
        for u in ls:
            act=u['act'];t=u['step'];delta=0;amount=u['actual'];spill=u['overflow']
            if t in selected:
                r=selected[t];p=r['ov_pre'];post=r['ov_post']
                assert u['choice']=='Rest' and p['max']==u['cap'] and p['hp']==u['hp']
                effects={name for name,n,on in p['native_counters'] if on}
                assert 'StoneHumidifier' in effects
                delta=post['max']-p['max']
                assert delta==5 and post['hp']-p['hp']==amount
                amount-=delta
                raw=p['max']*30//100+15*int('RegalPillow' in effects)
                assert amount==min(raw,p['max']-p['hp'])
                spill=raw-amount
                exceptions.append(dict(world=s,arm=k,act=act,step=t,hp=p['hp'],cap=p['max'],post_hp=post['hp'],
                                       post_cap=post['max'],ordinary=amount,capacity_bonus=delta,spill=spill))
            for scope in ['all']+(['dual'] if u['both'] else [])+(['controller'] if u['mode'] in ('planned','matched') else []):
                for gap in ['all','full' if u['missing']==0 else 'one' if u['missing']==1 else '2-5' if u['missing']<=5 else '6+']:
                    count=cnt[k,act,scope,gap]
                    count.update(dict(n=1,rest=int(u['choice']=='Rest'),smith=int(u['choice']=='Smith'),
                        actual=u['actual'],ordinary=amount,capacity_bonus=delta,overflow=spill,
                        other=int(u['choice'] not in ('Rest','Smith'))))
    for (k,act,scope,gap),c in sorted(cnt.items()):
        assert c['actual']==c['ordinary']+c['capacity_bonus'] and c['rest']+c['other']+c['smith']==c['n']
        rows.append(dict(arm=k,act=act,scope=scope,missing=gap,**c))
    return rows,exceptions,digest(src)
def concordance():
    data,_=collect('confirm')
    records={(a['arm'],a['seed']):a for a in data}
    seeds=load(U/'lock.json')['seeds']
    rows=[]
    for (x,y),act in product(PAIRS,['1','2']):
        counts=Counter()
        for s in seeds:
            a,b=[records[k,s]['boss'].get(act) for k in (x,y)]
            if not a or not b or a['enemy']!=b['enemy']:continue
            tag='rescue' if a['win']>b['win'] else 'loss' if b['win']>a['win'] else 'same'
            counts[tag]+=1
            for col in ['hp','ratio','relic','up','pot','risk']:
                direction='tie' if a[col]==b[col] else 'favor' if (a[col]>b[col])!=(col=='risk') else 'oppose'
                counts[tag+'_'+col+'_'+direction]+=1
        for tag in ['rescue','loss','same']:
            row=dict(pair=x+'-'+y,act=act,tag=tag,n=counts[tag])
            for col in ['hp','ratio','relic','up','pot','risk']:
                for label in ['favor','tie','oppose']:row[col+'_'+label]=counts[tag+'_'+col+'_'+label]
            rows.append(row)
    return rows
if __name__=='__main__':
    rows,extra,h=camp_effects()
    v=concordance()
    print(len(extra),sum(x['capacity_bonus'] for x in extra),sum(x['spill'] for x in extra),elapsed())
    if '--publish' in sys.argv:
        csvout(L,'camp_effects',rows)
        csvout(L,'camp_bonus',extra)
        csvout(L,'boss_signs',v)
        put(L/'effects.json',dict(native=h,additional=len(extra),bonus=sum(x['capacity_bonus'] for x in extra),
                                  overflow=sum(x['spill'] for x in extra)))
    else:
        for key,x in [('camp_effects',rows),('camp_bonus',extra),('boss_signs',v)]:
            with (L/(key+'.csv')).open(encoding='utf8',newline='') as f:
                assert list(csv.DictReader(f))==[{a:str(b) for a,b in r.items()} for r in x]
