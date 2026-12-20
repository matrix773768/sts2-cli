"""Pre-outcome selection. Pools contain only recoverable public states, never combat scores or suffixes."""
from bv import *
import public8 as pub
from keys8 import keys
from collections import defaultdict,Counter
from itertools import combinations
import random
def raw(phase,ix):
    path=U/'blocks'/phase/f'{ix:05d}.gz'
    z=load(path)
    for ref,record in zip(z['refs'],z['receipts'],strict=True):
        p=U/ref[2];assert digest(p)==ref[3]==record['hash']
        a=load(p)
        assert a['arm']=='L' and a['seed']==ref[0] and not a['forced']
        yield a
def rng(*args):
    return random.Random(int(sig(['BV8-blind-ABC-v2',*args])[:16],16))
def segment(t):return min(int(t*3),2)
def endpoints(rows,paths):
    base=rows[0]['ov_pre']
    result=[]
    for seq in paths:
        deck=list(base['deck'])
        for i,c in enumerate(seq):
            if c!=3:deck.append(rows[i]['ov']['candidates'][c]['projection']['deck'][-1])
        result.append(dict(base,deck=deck))
    return result
def compose(rows,s):
    gen=rng('permutation',s,[r['step'] for r in rows])
    paths=list(map(list,zip(*(gen.sample(range(4),4) for _ in rows))))
    ps=endpoints(rows,paths)
    d=[pub.edit(x,y) for x,y in combinations(ps,2)]
    if min(d)==0 or max(d)<2:return None
    return paths,d
def source(phase,blocks):
    places=defaultdict(list)
    skips=Counter()
    for i in blocks:
        for a in raw(phase,i):
            w=a['world'];s=a['seed'];pending={q['step']:q for q in a['query']}
            valid={r['step'] for r in pub.candidates(a)}
            windows=defaultdict(list)
            for r in w['rows']:
                j=r['step'];p=r['ov_pre']
                if j not in pending or pending[j]['after'] or not pending[j]['boss']:continue
                k=r['ov']['kind'];act=p['act']
                name=pending[j]['boss']
                if not name in pub.pool().names[pub.region(p)]['Boss']:continue
                if k!='route' and j not in valid:continue
                t=pub.progress(p,w['maps'][r['pre']['map']])
                it=dict(seed=s,act=act,t=t,region=pub.region(p),boss=name,step=j,block=i)
                if k=='route':
                    if p['phase']!='MapChoice' or p['floor'] in (0,16):continue
                    places['B'].append(dict(it,fingerprint=pub.fingerprint(p),steps=[],paths=[[]]))
                if j in valid:
                    places['A'].append(dict(it,steps=[j],paths=[[u] for u in range(4)]))
                    if windows[act] and p['floor']==windows[act][-1][0]['ov_pre']['floor']:continue
                    windows[act].append((r,it))
            for window in windows.values():
                for j,(_,it) in enumerate(window):
                    for length in range(min(5,len(window)-j),2,-1):
                        rows=[z[0] for z in window[j:j+length]]
                        value=compose(rows,s)
                        if not value:
                            skips['collapsed_or_short_edit']+=1
                            continue
                        paths,d=value
                        places['C'].append(dict(it,steps=[r['step'] for r in rows],paths=paths,distance=d))
                        break
    return places,skips

def balanced(phase,offset,kind,xs):
    # Rotate across public act, phase and region; distribute different ancestors ahead of extra endpoints.
    strata=defaultdict(lambda:defaultdict(list))
    for r in xs:strata[r['act'],segment(r['t']),r['region']][r['seed']].append(r)
    g=rng(phase,offset,kind)
    order=list(strata);g.shuffle(order)
    bags=[]
    for key in order:
        by=list(strata[key].values());g.shuffle(by)
        for x in by:g.shuffle(x)
        bags.append([a[i] for i in range(max(map(len,by))) for a in by if i<len(a)])
    return [a[i] for i in range(max(map(len,bags),default=0)) for a in bags if i<len(a)]
def path_of(phase,offset):return U/'plans'/phase/f'{offset:05d}.gz'
def plan(phase,offset,blocks,units,base,rep=1,split=False):
    safe()
    path=path_of(phase,offset)
    if path.exists():
        v=load(path)
        assert [v['blocks'],v['units'],v['key0'],v['repeats']]==[blocks,units,base,rep]
        return v
    places,skips=source(phase,blocks)
    used=set()
    for p in path.parent.glob('*.gz'):
        old=load(p)
        assert not set(old['blocks']).intersection(blocks)
        assert old['keyN']<=base
        for t in old['tasks']:
            if t['kind']=='B':used.add(t['fingerprint'])
    seq={k:balanced(phase,offset,k,places[k]) for k in 'ABC'}
    for k in seq:seq[k].reverse()
    records=[];key=base
    gen=rng(phase,offset,'quotas')
    # N/R 4:1 by prospective group; independent panel N only.
    for turn in range(units):
        slots=[]
        for kind,conditions in [('A','OOEB'),('B','OOOOOOEEEEBB'),('C','OEB')]:
            if split and kind!='A' and turn%4!=0:continue
            for c in conditions:slots.append((kind,c))
        gen.shuffle(slots)
        for kind,c in slots:
            entry=None
            while seq[kind]:
                x=seq[kind].pop()
                if kind=='B':
                    if x['fingerprint'] in used:
                        skips['duplicate_B']+=1
                        continue
                    used.add(x['fingerprint'])
                entry=x
                break
            if not entry:
                skips['short_'+kind]+=1
                continue
            root=sig([phase,kind,x['seed'],x['steps'],x['step']])
            protocol='N' if split or gen.randrange(5)!=0 else 'R'
            records.append(dict(entry,kind=kind,idx=len(records),phase=phase,group=root,unit=turn,
                      target=c,protocol=protocol,ix=key,rep=rep,keys=[keys(phase,j) for j in range(key,key+rep)]))
            key+=rep
    assert len({x['group'] for x in records})==len(records)
    record=dict(phase=phase,offset=offset,blocks=blocks,units=units,key0=base,keyN=key,repeats=rep,
        created=stamp(),inventory={k:len(v) for k,v in places.items()},skips=skips,tasks=records,
        planned=sum(len(q['paths'])*rep for q in records))
    save(path,record)
    print('planned',phase,offset,record['planned'],len(records),record['inventory'],dict(skips),flush=True)
    return record

def bind(t,a):
    assert a['seed']==t['seed']
    w=a['world'];lookup={r['step']:r for r in w['rows']}
    r=lookup[t['step']]
    header=next(x for x in a['query'] if x['step']==r['step'])
    assert header['boss']==t['boss'] and not header['after']
    p=dict(r['ov_pre'],boss=t['boss'])
    assert t['act']==p['act'] and pub.region(p)==t['region']
    assert pub.progress(p,w['maps'][r['pre']['map']])==t['t']
    rows=[lookup[i] for i in t['steps']]
    if t['kind']=='B':assert pub.fingerprint(p)==t['fingerprint']
    eligible={r['step'] for r in pub.candidates(a)}
    assert all(r['step'] in eligible and r['ov_pre']['act']==p['act'] for r in rows)
    g=rng('foes',t['group'])
    target=t['target']
    opp=pub.targets(p)
    if target=='O':law=pub.first_mixture(p,pub.history(w,t['step']))
    else:law=[(e,1/3) for e in opp[1:4]] if target=='E' else [(p['boss'],1.)]
    names,probs=zip(*law)
    enemies=g.choices(names,weights=probs,k=t['rep'])
    # One enemy per training root. Independent ordinary folds sample their legal mixture afresh.
    if target=='E':enemies=[enemies[0]]*len(enemies)
    reqs=[]
    for j,(seed,key) in enumerate(t['keys']):
        group=[]
        for path in t['paths']:
            q=dict(bv8=True,seed=seed,key=key,origin=t['seed'],prefix=w['tape'][:t['step']],
                hp='full' if t['protocol']=='N' else 'actual',enc=enemies[j],act2_standard=p['act']==2)
            items=[]
            for b,(i,c) in enumerate(zip(t['steps'],path,strict=True)):
                items.append(dict(act=p['act'],step=i,gap=w['tape'][t['steps'][b-1]:i] if b else [],pick=c))
            if items:q['rp6']=dict(domain='bv8',adjacent=True,items=items)
            group.append(q)
        reqs.append(group)
    states=endpoints(rows,t['paths']) if rows else [p]
    return p,states,reqs,law
def branch(phase,blocks,n):
    # One root per world. Selection has no access to the run result or later survival.
    places,_=source(phase,blocks)
    rows=balanced(phase,blocks[0],'branch',places['A'])
    result=[];seen=set()
    for r in rows:
        if r['seed'] in seen:continue
        seen.add(r['seed']);result.append(r)
        if len(result)==n:break
    assert len(result)==n
    return result
