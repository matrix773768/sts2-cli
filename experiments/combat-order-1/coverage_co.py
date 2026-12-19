"""Menu comparison on blinded first public roots. No inference about expansion order."""
from rp_stats_co import *
from live_co import tags,wire,token,orient
from order_review import independently_pick
from itertools import combinations
def stage(role,write=False):
    p=Z/role;data=obj(p/'audit.json.gz');arms=variants(role)
    records=[];test=Counter()
    for j,r in enumerate(data['rows']):
        safe()
        raw=load(r['ref']);good={a['name']:a for a in r['answers']}
        g={name:v['world']['search_log'][0] for name,v in raw['answers'].items() if name in good}
        assert len({good[t]['root'] for t in g})==1 and all(l['step']==0 for l in g.values())
        seen={};paths={};out={};modes={}
        for name,l in g.items():
            arm,b,s=arms[name]
            if not b:continue
            for row in raw['answers'][name]['world']['search_log']:
                independently_pick(row,arm);test['decision_logs']+=1
            key0=(b,s if arm in ('A','ALL') else 0)
            signature=wire([l['options'],l['prefixes'],l.get('scores'),l['co']['root'],l['stats']])
            if key0 in modes:
                assert signature==modes[key0]
                test['fixed']+=1
            modes[key0]=signature
            paths[name]={tuple(v['actions']) for v in l['options']}
            out[name]={wire(v['end']) for v in l['options'] if not v['end'].get('terminal')}
            for v in l['options']:
                if not v['end'].get('terminal'):seen.setdefault(wire(v['end']),v['end'])
        down=set();edges=0
        accepted={k:token(v) for k,v in seen.items()}
        for a,b in combinations(accepted,2):
            u=orient(accepted[a],accepted[b])
            if type(u)==tuple:
                down.add(b if u[0]==1 else a);edges+=1
        front={k for k,v in accepted.items() if v is not None}-down
        if 'W96' not in g:continue
        w=g['W96'];i=w.get('chosen',w.get('chance_override'))
        ref=w['options'][i] if i!=None else None
        baseline=next((x for x in w['options'] if x['reference']),None)
        for name,o in out.items():
            arm,b,s=arms[name]
            if arm not in ('A','W'):continue
            l=g[name];cards=good[name]['opening']
            traits={t.split('/')[0] for c in cards for t in tags(c)}
            steps=l['stats']['steps']
            def kept(v):
                if not v:return 0
                return int(tuple(v['actions']) in paths[name] or any(q['end']==v['end'] for q in l['options']))
            reached=len(o&front)
            records.append(dict(id=j,room=r['room'],name=name,steps=steps,early=int(steps<b),paths=len(paths[name]),unique=len(o),
               frontier=reached,union=len(seen),target=len(front),edges=edges,hits=int(reached>0),
               new=len((o&front)-out['W96']),lost=len((out['W96']&front)-o),overlap=len(o&out['W96']),w_size=len(out['W96']),
               w_available=int(bool(ref)),w_kept=kept(ref),base_available=int(bool(baseline)),base_kept=kept(baseline),
               first_tried=l['stats']['root_tried'],legal=l['stats']['legal'],
               **{'mechanism_'+k:int(k in traits) for k in ('block','draw_energy','exhaust','self_loss','strength','vulnerable','id')}))
    table=[]
    for name in sorted({x['name'] for x in records}):
        selected=[x for x in records if x['name']==name]
        sums={k:sum(x[k] for x in selected) for k in list(records[0])[3:]}
        table.append(dict(name=name,n=len(selected),**sums,front_per100=100*sums['frontier']/max(1,sums['steps'])))
    if write:
        csvout('coverage.csv',table);csvout('openers.csv',records)
        emit('development.json',dict(rows=len(records),versions=data['n'],n=len(data['rows']),issues=sum(len(r['issues']) for r in data['rows']),checks=test))
    return test,table
