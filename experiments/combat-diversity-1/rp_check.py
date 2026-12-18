"""Independent cold reader. Rebuild denominators, occurrence clocks and check every positive witness."""
from cd import *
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
    assert len(menu)==r['calls']
    total=0
    for t,m in menu.items():
        row=obs['rows'][t]
        names={tuple(row['hand'][i][:2]) for _,i in row['cards']}
        relevant={k for tag in FOCUS for side in rules[tag] for k in side}
        total+=sum(k in relevant for k,lv in names)
    assert total==len(r['opps'])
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
    safe(True)
    b=load(p);g=load(b['checks']);stats=Counter();out=[];events=[];failed=[]
    for r,e,ref in zip(b['rows'],g['rows'],g['refs'],strict=True):
        x=load(ref);t=x['assignment'];uid=t['unit']
        assert ref==r['bundle'] and r['unit']==uid==e['id'] and t['arm']==r['arm'] and t['i']==r['key']
        assert r['proof_cpu']==e['cpu'] and r['cpu']==x['cpu_ns']/1e9
        assert r['battle']==x['answer']['cpu_ns']/1e9
        post=None
        if e['full']:
            assert x['status']=='FULL' and sig(x['answer']['proof'])==e['outer']
            assert sig(x['answer']['world']['tape'])==e['tape']
            assert x['trace']['first'][e['trimmed']:]==e['opening']
            x['trace']['first']=e['opening'];assert sig(x['trace'])==e['trace']
            samples=[s for q in x['answer']['info']['b_receipts'] for s in q['samples']]
            assert sig([s['proof'] for s in samples])==e['inner'] and len(samples)==e['nested']
            stats.update(full=1,nested=len(samples),cs=e['cs'],trimmed=int(bool(e['trimmed'])),removed=e['trimmed'])
            post=occurrence(r,x,stats,config)
            events.extend(dict(unit=uid,**entry) for entry in r['events'])
        else:
            failed.append(dict(id=uid,status=x['status'],arm=t['arm'],started=x['started'],public_pairs=x['source']['pairs'],
                reasons=dict(Counter(s['status'] for q in x['answer']['info']['b_receipts'] for s in q['samples'] if not s['verified']))))
        out.append([t,post,r.get('donors',[]),r.get('h'),r['cpu'],r['proof_cpu'],r['battle'],ref['sha256']])
    return out,stats,events,failed
def setup():
    global config
    gc.disable();config=read(Z/'design.json')['rules']
def main():
    safe(True);seq=[];count=Counter();events=[];failures=[]
    with ProcessPoolExecutor(4,initializer=setup) as pool:
        for i,(rows,c,evs,bad) in enumerate(pool.map(group,read(Z/'evidence.json')['blocks'])):
            seq.extend(rows);count.update(c);events.extend(evs);failures.extend(bad)
            if i%64==0:print(i,len(seq),count['cs'],flush=True)
    lock=read(Z/'lock.json');design=read(Z/'design.json');plan=load(lock['dispatch'])
    assert [q[0] for q in seq]==plan and len(seq)==len({t['unit'] for t in plan})
    assert [x for p in sorted((Z/'main/issued').glob('*.json')) for x in read(p)]==plan
    assert {x['unit'] for x in plan}.isdisjoint(v['unit'] for v in design['pilot'])
    v=read(Z/'main/verified.json')
    assert all(count[k]==v['stats'][k] for k in ('full','cs','nested'))
    ref=stable(Z/'checks.json.gz',dict(plan=lock['dispatch'],verified=pin(Z/'main/verified.json'),units=seq,
        counts=count,issues=failures,events=sig(events),code=sha(Path(__file__))))
    print(count,failures,ref)
if __name__=='__main__':main()
