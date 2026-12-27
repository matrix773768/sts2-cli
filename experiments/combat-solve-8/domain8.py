"""Breakdowns of the complete DEV panel, with explicit stage denominators."""
from ctx8 import *
from cohort8 import verify
from collections import Counter,defaultdict
def aggregation(rows):
    out=dict(panel=len(rows),donors=len({r['donor']for r in rows}),prior6=sum(r['s6']for r in rows),
             prior7=sum(r['s7']for r in rows),retained=sum(r['s7']and r['menu']for r in rows),
             gained=sum(not r['s7']and r['menu']for r in rows),multigain=sum(r['parent_blocks']>1 and r['menu']for r in rows),
             declined=sum(not r['static']for r in rows),no_menu=sum(r['static']and not r['menu']for r in rows))
    for name in ['static','menu','quoted','done','fast']:
        ok=[r for r in rows if r[name]]
        out[name]=len(ok);out[name+'_donors']=len({r['donor']for r in ok})
    out.update(untested=sum(r['state']=='missing'for r in rows),
               unresolved=sum(r['menu']and not r['done']and r['state']!='missing'for r in rows),
               slow_or_unpaired=sum(r['done']and not r['fast']for r in rows),
               withdrawn=sum(r['s7']and not r['menu']for r in rows))
    return out
def run():
    c=verify();arm=c['arm'];panel=read(Z/'census.gz')
    scan=read(Z/f"scan/{c['scan']}.gz");assert not scan['fails']
    local=read(D/'CHECK.json');assert local['seal']==hashfile(Z/'freeze.json')
    details={};active=Counter();side=Counter()
    for label in ('transfer','balance'):
        a=read(Z/f'study/valid-{label}.gz')
        active.update(a['fired']);side.update(a['alternate'])
        for item in a['items']:
            assert item['key']not in details
            details[item['key']]=item
    lines=[];buckets=defaultdict(list);hurdles=defaultdict(list);effects=defaultdict(set)
    for r,t,g,m,p in zip(preflight(),panel,read(Z/'gates.gz'),scan['rows'],read(Z/'parent.gz'),strict=True):
        idx=key(r)
        assert t['id']==g['key']==m['key']==p['key']==idx and t['room']==m['room']==g.get('room',r['room'])
        assert bool(g['seven'])==bool(t['bars']) and p['passed']==m['previous'] and m['menu']==(idx in details)
        a=details.pop(idx,{})
        room=t['room'];bar=m['blocks']
        line=dict(rank=t['rank'],donor=t['donor'],room=room,area=t['area'],lanes=t['targets'],prior=int(t['prior']),held=int(t['hold']),
                  s6=int(not g['six']),s7=int(m['previous']),parent_blocks=len(set(t['bars'])),static=int(m['static']),
                  menu=int(m['menu']),actions=m.get('legal',''),quoted=a.get('quoted',0),done=a.get('done',0),fast=a.get('fast',0),
                  source=a.get('source',''),j=a.get('j',''),state=a.get('status',{}).get(arm,'declined'),issues='|'.join(sorted(set(bar))))
        lines.append(line)
        target=str(t['targets'])
        for family,name in [('total','All'),('room',room),('area',t['area']),('targets',target),('room_targets',room+' '+target),
                            ('origin',room+(' S7'if line['s7']else' added or refused')),('history',('reserved'if t['hold']else'not reserved')),
                            ('old_blocks',room+' '+('2+'if line['parent_blocks']>=2 else str(line['parent_blocks']))),
                            ('exposure','prior'if t['prior']else'other')]:
            buckets[family,name].append(line)
        for k in set(bar):hurdles[k].append((room,len(set(bar)),t['rank']))
        for k in set(t['deck']):effects['play.'+k].add(t['rank'])
        for k in set(t['pots']):
            if k:effects['drink.'+k].add(t['rank'])
    assert not details
    groups=[]
    for (family,name),rs in sorted(buckets.items()):
        if family=='area':assert len({r['room']for r in rs})==1
        agg=aggregation(rs)
        if family in ('total','room'):
            other=local['total'][name]
            assert agg['prior7']==other['previous']and agg['done']==other['complete']and agg['fast']==other['practical']
            assert agg['static']==other['static']and agg['quoted']==other['quoted']and agg['menu_donors']==other['donors']
            print(family,name,agg)
        groups.append(dict(group=family,cell=name,room=rs[0]['room']if len({r['room']for r in rs})==1 else'Both',**agg))
    barriers=[]
    for k,h in sorted(hurdles.items(),key=lambda p:(-len(p[1]),p[0])):
        count=Counter((r,n==1)for r,n,i in h)
        barriers.append(dict(block=k,n=len(h),single=sum(n==1 for r,n,i in h),Normal=sum(r=='Normal'for r,n,i in h),N_only=count['Normal',True],
                             Weak=sum(r=='Weak'for r,n,i in h),W_only=count['Weak',True],example=h[0][2]))
    evidence=[]
    support={k['rank']:k for k in lines}
    for effect in sorted(set(active)|set(side)|set(effects)):
        group=effects[effect]
        evidence.append(dict(action=effect,panel_having=len(group),menu_having=sum(support[i]['menu']for i in group),
                       complete_having=sum(support[i]['done']for i in group),actual=active[effect],alternative=side[effect]))
    totals=aggregation(lines)
    print('sources',totals['prior6'],totals['prior7'],len(hurdles),len(evidence),sum(active.values()),sum(side.values()))
    assert totals['prior6']==3246 and totals['prior7']==3308
    csv8(D/'SCOPE.csv',lines);csv8(D/'STRATA.csv',groups);csv8(D/'BLOCKS.csv',barriers);csv8(D/'ACTIONS.csv',evidence)
if __name__=='__main__':run()
