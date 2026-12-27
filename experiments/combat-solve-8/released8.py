"""Post-withdrawal evidence views. Original locked census and trial tables are read-only."""
from ctx8 import *
from mix8 import deck,setup_key
from collections import Counter,defaultdict
def table(name):
    with (D/name).open(encoding='utf8')as f:return list(csv.DictReader(f))
def summaries():
    preflight();contract=read(D/'DOMAIN.json');withdrawn={r['rank']:r for r in contract['withdrawals']}
    assert contract['data']==hashfile(D/'SCOPE.csv')
    runs={(r['source'],r['j']):r for n in ['EXTRA.csv','PAIRED.csv']for r in table(n)}
    by_id={};output=[];panels=defaultdict(list);all_decks=Counter();held=Counter()
    for r,t in zip(read(Z/'census.gz'),table('SCOPE.csv'),strict=True):
        rank=r['rank'];w=withdrawn.get(rank);reason='|'.join(w['issues'])if w else t['issues']
        assert rank==t['rank']and r['donor']==t['donor']and r['area']==t['area']and r['room']==t['room']
        assert rank not in by_id
        initial=int(t['menu']);accepted=int(initial and not w);use='keep'if accepted else'withdraw'if w else'refuse'
        m=runs.pop((t['source'],t['j'])) if initial else None
        if initial:
            assert t['donor']==m['donor']and m['rank']==rank and all(t[a]==m[a]for a in ['done','fast','quoted'])
        if accepted:assert all(t[a]=='1'for a in ['static','quoted','done','fast'])and not reason
        else:assert reason and not int(t['s7'])
        output.append(dict(rank=rank,source=t['source'],j=t['j'],old=t['s7'],decision=use,reason=reason))
        by_id[rank]=[r,t,m,accepted]
        room=t['room'];all_decks[deck(r)]+=1
        if accepted:held[deck(r)]+=1
        for group,sub,cell in [('total','All','All'),('room',room,room),('area',room,r['area']),('targets',room,t['lanes']),
              ('source',room,'old'if t['s7']=='1'else'new'),('prior_blocks',room,min(int(t['parent_blocks']),3))]:
            panels[(group,sub,str(cell))].append(rank)
    assert not runs
    print('all/some/none',sum(held[k]==n for k,n in all_decks.items()),sum(0<held[k]<n for k,n in all_decks.items()),sum(not held[k]for k in all_decks))
    out=[]
    for (group,room,cell),ids in sorted(panels.items()):
        full=[by_id[i]for i in ids];keep=[(r,t,m) for r,t,m,a in full if a]
        rows=[r for r,t,m in keep];m=[x for r,t,x in keep]
        pairs=len(rows);s7=sum(int(t['s7'])for _,t,_,a in full)
        def total(k):return sum(int(x[k])for x in m)
        cost=total('P_loss')-total('math_loss')
        record=dict(group=group,room=room,cell=cell,panel=len(ids),donors=len({r['donor']for r,t,x,a in full}),s7=s7,
            declined=sum(not int(t['menu'])for r,t,x,a in full),withdrawn=sum(rank in withdrawn for rank in ids),
            final=pairs,gained=pairs-s7,final_donors=len({x['donor']for x in rows}),decks=len(set(map(deck,rows))),
            variants=len(set(map(setup_key,rows))),kinds=len({c.rstrip('+')for r in rows for c in r['deck']}),
            levels=len({c for r in rows for c in r['deck']}),relics=len({k for r in rows for k,v in r['relics']}),
            potions=len({k for r in rows for k in r['pots']}),areas=len({r['area']for r in rows}),
            P_loss=total('P_loss'),r_loss=total('math_loss'),P_dead=total('P_dead'),r_dead=total('math_dead'),
            P_drinks=total('P_drink'),r_drinks=total('math_drink'),P_discards=total('P_discard'),r_discards=total('math_discard'),
            rescued=sum(int(x['P_dead'])>int(x['math_dead'])for x in m),reverse=sum(int(x['P_dead'])<int(x['math_dead'])for x in m),
            gain=cost,mean_gain=cost/pairs if pairs else'',max_ratio=max((float(x['ratio'])for x in m),default=''))
        assert record['declined']+record['withdrawn']+pairs==len(ids)
        if group in ('total','room'):
            ref=contract['final'][room]
            assert record['final']==ref['practical']==ref['static']and record['final_donors']==ref['donors']
            assert record['decks']==ref['decks']
            print(room,pairs,record['variants'],record['kinds'],record['levels'],record['relics'],record['potions'],record['mean_gain'])
        out.append(record)
    csv8(D/'ELIGIBILITY.csv',output);csv8(D/'FINAL-STRATA.csv',out)
if __name__=='__main__':summaries()
