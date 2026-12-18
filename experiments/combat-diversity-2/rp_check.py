"""Independent cold reader. Rebuild denominators, occurrence clocks and check every positive witness."""
from entrance import *
from concurrent.futures import ProcessPoolExecutor
import gc
def occurrence(r,x,stats,rules):
    obs=x['trace'];f=x['answer']['world']['settled'][0]
    ref=[c['kind'] for c in obs['root']['entry']['deck']]
    pending=[None];plays={};powers={};erased={};timeline={};times=[];valid=[];links={}
    for i,row in enumerate([dict(events=obs['first'],cs=[])]+obs['rows'],-1):
        if i>=0:
            assert f['actions'][i]==[i,row['raw'],row['name']]
            valid.extend([i,c] for c in row['cs'])
        for j,s in enumerate(row['events']):
            v=s.split();k=v[0];t=(i,j);timeline[t]=v
            stats['tap_'+k]+=1
            if v[:3]==['slam','0','0']:stats['slam_at_zero']+=1
            def own(card):
                a,u,n=card;n=int(n)
                return (0<=n<len(ref) and ref[n]==a and plays.get(u)==card)
            if k in ('manual','auto'):plays[v[2]]=v[1:]
            elif k=='power' and len(v)>6 and 'Player' in v[6] and int(v[2])>0 and own(v[3:6]):
                powers[v[1]+'Card']=v[3]
            elif k=='picked' and pending[0]:
                links[v[1]]=pending[0];pending[0]=None
            if k=='prompt':pending[0]=v[1:]
            if k=='push':
                a=v[2:5] if v[2]!='-' else links.get(v[1],['-','0','-1'])
                if own(a) and a[0] in rules['exhaust'][0]:erased[v[1]]=(t,a[0])
            if k=='C':times.append(t)
    assert f['cs']==valid and [t[0] for t in times]==[a[0] for a in valid] and r['clock']==list(map(list,times))
    assert len(f['cs'])==r['C'] and r['hp']==f['hp'] and r['win']==int(f['win'])
    assert sig(sorted(obs['root']['fields']['cards']))==r['h']
    assert obs['end']==x['answer']['resource_proof']['end']
    menu={m['step']:m for m in x['answer']['world']['search_log']}
    assert len(menu)==r['roots']
    total=0
    for t,m in menu.items():
        row=obs['rows'][t]
        names={tuple(row['hand'][i][:2]) for _,i in row['cards']}
        relevant={k for tag in FOCUS for side in rules[tag] for k in side}
        total+=sum(k in relevant for k,lv in names)
    assert total==len(r['opps'])
    for tag in FOCUS:
        turns=defaultdict(set);same=set();path=set()
        for step,row in enumerate(obs['rows']):
            avail={row['hand'][i][0] for _,i in row['cards']}
            turns[row['turn']].update(avail)
            for pair in r['pairs'][tag]:
                if set(pair)<=avail:same.add(step)
                if any(set(pair)<={v[1] for v in seq} for seq in row['paths'] if seq):path.add(step)
        assert bool(same)==r['metrics'][tag]['same_step'] and bool(path)==r['metrics'][tag]['same_path']
        assert any(set(pair)<=hand for pair in r['pairs'][tag] for hand in turns.values())==r['metrics'][tag]['same_turn']
    stats['roots']+=len(menu);stats['legal_keys']+=total
    for o in r['opps']:
        assert menu[o['step']]['actor']==o['actor'] and obs['rows'][o['step']]['raw']==o['actual']
    main=defaultdict(set);unknown=set();broad=defaultdict(set)
    for e in r['events']:
        tag=e['tag'];name=e['use'];at=tuple(e['at']);v=timeline[at];d=e['detail']
        post=[i for i,t in enumerate(times) if at<t]
        assert post==e['post'] and len(times)-len(post)==e['before']
        broad[tag].update(post)
        if e['state']=='unknown' and post:unknown.add(tag)
        if e['state']!='strict':continue
        actors=set(e['source'].split('|'))
        assert actors and actors<=set(rules[tag][0]) and actors<=set(ref)
        assert name in rules[tag][1] and name in ref
        if name.endswith('Card'):assert powers.get(name)==name,(r['unit'],e,powers)
        if name in ('FeelNoPainCard','DarkEmbraceCard'):
            a,b=tuple(d['push']),tuple(d['entered'])
            assert a<b<at and a[0]==at[0] and b[0]==at[0]
            assert timeline[a][:2]==['push',v[1]] and timeline[b]==['enter',v[1],'true','false']
            assert v[0]==('feel' if name=='FeelNoPainCard' else 'dark') and int(v[2])==e['amount']>0
            assert v[1] in erased and erased[v[1]][1] in actors
        else:
            b=tuple(d['start']);m=timeline[b];assert b<at and at[0]==b[0]
            if name=='BarricadeCard':
                assert m[0]=='keep' and v[0]=='retained' and int(m[1])==int(v[1])>d['other_cap']
            else:
                assert any(timeline[at[0],j][:1]==['damage'] and timeline[at[0],j][3]=='Monster' for j in range(b[1]+1,at[1]))
                if name=='JuggernautCard':
                    c=tuple(d['block']);g=timeline[c]
                    assert c<b and c[0]==at[0] and m[0]=='jug' and v[0]=='jug_done'
                    assert g[0]=='block' and g[1]==m[1] and g[3:]==m[2:] and own(m[2:]) and g[3] in actors
                elif name=='BodySlam':
                    assert m[0]=='slam' and own(m[3:6]) and int(m[1])==int(m[2])>d['other_cap']
                else:
                    assert name=='AshenStrike' and m[0]=='ash' and own(m[3:6])
                    assert d['targets'] and set(d['targets'])<=set(m[6].split(','))
                    assert any(u in erased and erased[u][0]<b and erased[u][1] in actors for u in d['targets'])
        stats['strict_'+name]+=1;main[tag].update(post)
    for key in ('exhaust','block','union'):
        targets=set(FOCUS) if key=='union' else {key}
        indices=set.union(*(main[k] for k in targets));wider=set.union(*(broad[k] for k in targets))
        ms=r['metrics'][key]
        assert sorted(indices)==ms['post'] and len(indices)==ms['Cs'] and bool(indices)==ms['hit']
        assert (bool(unknown&targets) and not indices)==ms['unknown']
        assert len(wider)==ms['broad_C']
    return sorted(main['block']|main['exhaust'])
def group(p):
    safe(True);b=load(p);g=load(b['index']);stats=Counter();out=[];events=[];issues=[]
    for r,e,ref in zip(b['rows'],g['rows'],g['refs'],strict=True):
        x=load(ref);t=x['assignment'];uid=t['unit']
        assert ref==r['bundle'] and r['unit']==uid==e['id'] and all(t[k]==r[k] for k in t)
        assert r['cold']==e['cpu'] and r['active']==x['cpu_ns']/1e9 and r['paid']==e['cpu']+x['cpu_ns']/1e9
        assert r['native_cpu']==x.get('answer',{}).get('cpu_ns',0)/1e9
        ctx=envs()[t['env']];assert ctx['room']==t['room'] and ctx['floor']==t['floor']
        if e['full']:
            a=x['answer'];w=a['world']
            assert x['status']=='FULL' and sig(a['proof'])==e['outer']
            assert sig(w['tape'])==e['tape'] and sig(x['trace'])==e['trace']
            assert x['trace']['first']==e['opening'] and 'C' not in e['opening']
            first=x['pre'];h=first['fields']['trace']
            assert h['before']==ctx['pre']['resource'] and h['move']==ctx['pre']['move']
            if t['arm']!='F':assert h['before']==h['effective']
            assert (h['effective']['hp'],h['effective']['max'])==(r['hp_pre'],r['max_pre'])
            assert h['before']['floor']+1==r['floor'] and h['len']==len(first['entry']['deck'])
            if t['arm']=='A':assert sig(first)==ctx['root']
            if t['stage']=='two':
                assert h['cursor']==[0]*9 and h['after'][0]>0
                assert sig(first['opening']['hand'])==r['hand']
                assert t['battle']==int(digest('future-combat','two',t['i'],t['trial'])[:16],16)
            if t['stage']=='elite':
                assert r['where']<r['floor']
                if t['arm']!='A':assert r['where']==base()['elite'][t['g']]['where']
            samples=[s for q in a['info']['b_receipts'] for s in q['samples']]
            assert all(s['verified'] for s in samples)
            assert sig([s['proof'] for s in samples])==e['inner'] and len(samples)==e['nested']
            stats.update(full=1,nested=len(samples),cs=e['cs'])
            post=occurrence(r,x,stats,config)
            events.extend(dict(unit=uid,**entry) for entry in r['events'])
        else:
            post=None;issues.append(dict(unit=uid,kind=r['issue'],reasons=r['reasons']))
        fields=('unit','stage','arm','i','env','group','h','enc','status','native_cpu','paid','active','cold','win','hp','C','hand','side','trial')
        out.append(dict({k:r.get(k) for k in fields},packet=ref['sha256'],post=post))
    return out,stats,events,issues
def setup():
    global config
    gc.disable();config=base()['rules']
def main():
    safe(True);seq=[];count=Counter();events=[];failures=[];todo=[];planned=[];verified=Counter()
    for stage in ('one','two','elite'):
        src=read(Z/stage/'analysis.json');todo+=src['blocks'];planned+=plan(stage)
        assert plan(stage)==[x for p in sorted((Z/stage/'issued').glob('*.json')) for x in read(p)]
        verified.update(load(src['index'])['stats'])
    with ProcessPoolExecutor(4,initializer=setup) as pool:
        for i,(rows,c,evs,bad) in enumerate(pool.map(group,todo)):
            seq.extend(rows);count.update(c);events.extend(evs);failures.extend(bad)
            if i%50==0:print(i,len(seq),count['cs'],flush=True)
    assert [q['unit'] for q in seq]==[t['unit'] for t in planned] and len(seq)==len({t['unit'] for t in planned})
    assert {x['unit'] for x in planned}.isdisjoint(v['unit'] for v in plan('pilot'))
    assert all(count[k]==verified[k] for k in ('full','cs','nested'))
    ref=stable(Z/'checks.json.gz',dict(units=seq,counts=count,issues=failures,events=sig(events),code=sha(Path(__file__))))
    print(count,failures,ref)
if __name__=='__main__':main()
