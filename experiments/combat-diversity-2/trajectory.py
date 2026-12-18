"""Extract public trajectory statistics and CD1 evidence on cold-verified bundles."""
from entrance import *
sys.path.insert(0,str(C1))
import evidence,effects
sys.path.remove(str(C1))
evidence.rules=lambda:base()['rules']
TAGS=(*FOCUS,'union')
STAGES=('one','two','elite')
def verified(ref,c):
    x=load(ref);a=x['assignment'];assert a['unit']==c['id'] and x['status']==c['status']
    if c['full']:
        assert sig(x['trace'])==c['trace'] and sig(x['answer']['world']['tape'])==c['tape']
    return x
def availability(tag,trace,pairs,opps):
    turns=defaultdict(set);same_step=False;route=False;compare=False
    def covers(cards):return any(a in cards and b in cards for a,b in pairs)
    for r in trace['rows']:
        avail={r['hand'][i][0] for _,i in r['cards']}
        turns[r['turn']].update(avail)
        same_step|=covers(avail)
        for p in r['paths']:
            if p and covers({c[1] for c in p}):route=True
    d=defaultdict(set)
    for o in opps:
        if o['dual'] and tag in o['tags']:d[o['step']].add(o['card'])
    compare=any(covers(v) for v in d.values())
    return dict(same_turn=int(any(covers(v) for v in turns.values())),same_step=int(same_step),
        same_path=int(route),dual_same_root=int(compare))
def extract(x,c):
    t=x['assignment'];u=t['unit'];env=envs()[t['env']];z=env['pre']['resource'];m=x.get('source')
    if m==None:m=expected(t)[1]
    a=x.get('answer',x.get('partial',{}))
    out=dict(**t,status=x['status'],started=int(x['started']),h=m['h'],ordered=m['h2'],gap=m['gap'],where=m['where'],
         hp_pre=64 if t['arm']=='F' else z['hp'],max_pre=80 if t['arm']=='F' else z['max'],side=env.get('side'),
         root=sig(x['pre']) if x.get('pre') else None,active=x['cpu_ns']/1e9,cold=c['cpu'],native_cpu=a.get('cpu_ns',0)/1e9,
         paid=x['cpu_ns']/1e9+c['cpu'],wall=x['seconds'],donors=m['donors'])
    if not c['full']:
        bad=[s.get('status') for q in a.get('info',{}).get('b_receipts',[]) for s in q['samples'] if not s['verified']]
        out.update(stop=a.get('world',{}).get('status'),issue='inner' if bad else x['status'],reasons=dict(Counter(bad)))
        return out
    w=a['world'];v,=w['settled'];tr=x['trace'];cs=[r[1]['hp'] for r in v['cs']]
    actions=tr['rows'];first=x['pre']['opening'];ev=effects.track(tr,evidence.rules())
    assert len(ev['clock'])==c['cs']==len(cs)
    measures,pairs,extra=evidence.coverage(tr,ev['events'])
    opps=list(evidence.opportunities(a,actions,u))
    for tag in FOCUS:
        measures[tag].update(availability(tag,tr,pairs[tag],opps))
    metrics={k:measures[k] for k in TAGS}
    assert not any(tag=='C' for tag in tr['first'])
    return dict(out,**extra,**ev,metrics=metrics,pairs={k:pairs[k] for k in FOCUS},opps=opps,
          win=int(v['win']),hp=v['hp'],entry=first['hp'],potions=v['potions'],belt=first['potion_slots'],
          start_potions=len(first['potions']),energy=first['max_energy'],size=len(x['pre']['entry']['deck']),
          relics=len(x['pre']['entry']['relics']),C=len(cs),first=cs[0] if cs else None,last=cs[-1] if cs else None,
          turns=actions[-1]['turn'],steps=len(actions),roots=len(w['search_log']),nested=c['nested'],hand=sig(first['hand']),
          trace=c['trace'],tape=c['tape'],stop=w['status'],opening_events=len(tr['first']),auto_open=sum(e.startswith('auto ') for e in tr['first']))
def gather(phases=STAGES):
    for phase in phases:
        for ref in read(Z/phase/'analysis.json')['blocks']:
            yield from load(ref)['rows']
def compact(rows):
    cols=list(dict.fromkeys(k for r in rows for k in r))
    return dict(columns=cols,rows=[[r.get(k) for k in cols] for r in rows])
def decode(p):
    q=obj(p);return [dict(zip(q['columns'],r,strict=True)) for r in q['rows']]
