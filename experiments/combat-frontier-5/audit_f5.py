"""Independent cold reconstruction. No production exchange or new native selector imported."""
from contrast_f5 import *
from statistics import fmean
from math import isfinite
from time import perf_counter_ns as tick
def keypair(b,j,fold):
    root=f"{b['seed']}:{len(b['prefix'])+j}"
    return [int.from_bytes(hashlib.blake2b(repr(('conditional-sample',root,fold,i)).encode(),
        person=b'REP18_CHANCE0',digest_size=16).digest()[:8],'little')>>1 for i in range(2)]
def challenge(actions,values):
    if values[0]is None:return actions[0]
    scores=[(x,-i)for i,x in enumerate(values)if x is not None]
    best,i=max(scores)
    return actions[-i] if best-values[0]>1 else actions[0]
def local(l,raw):
    """Check F scores and H edge application from published local evidence."""
    if 'co'not in l:return raw
    c=l['co'];assert c['limit']==192 and c['actor']==0 and not any(c['calls'])
    initial,final,d=c['local']
    assert initial==raw
    n=l['count'];ix=raw%n
    if d is None:
        assert initial==final
        return raw
    assert ix==d['old']and not l['pending_root']
    near=[k for k,x in enumerate(l['options'])if not x['end'].get('terminal') and
        x['end'].get('choice')is None and l['scores'][ix]-l['scores'][k]<=.5]
    assert d['eligible']==near and len(near)==len(d['f'])>=2
    incoming=defaultdict(set)
    for i,j in d['H']:incoming[j].add(i)
    active=set(range(len(near)))
    keep=[k for k in active if not incoming[k]]
    pick=ix
    while active:
        remove=[k for k in active if not active.intersection(incoming[k])]
        if not remove:break
        active.difference_update(remove)
    if not active:
        k=max(keep,key=lambda j:(d['f'][j],l['scores'][near[j]],-j))
        pick=near[k]
    assert final==raw-ix+pick and pick==d['new']
    return final

def quote_check(rows,keys,lane,deck,totals):
    for batch in rows:assert [s['key']for s in batch]==keys
    seq=[s for batch in rows for s in batch]
    live=[s['first_c']['board']for s in seq if s['status']=='FirstC']
    if live:
        assert all(x['phase']=='PlayerTurnStart' and not x.get('terminal')for x in live)
        values=iter(lane.compact_values(live,deck))
    for s in seq:
        if s['status']=='FirstC':
            value=next(values)
            assert s['quote']==value and isfinite(value),('conditional value',value,s['quote'])
            totals['first_c']+=1
        elif 'failure'in s:totals['unsupported']+=1
        else:
            assert s['quote']==s['terminal']['hp']==s['hp']
            totals['terminal_sample']+=1
    return [None if any('failure'in s for s in batch)else fmean(s['quote']for s in batch)for batch in rows]

def certify(l,extra,b,lane,frames,ledger):
    step=l['step'];board=frames[step]['board'];deck=frames[step]['deck']
    legal=frames[step]['detail'];base=l['actor'];options=l['options'];n=len(options)
    assert l['baseline_binding']['action']==legal[base],('actor binding',step)
    assert l['pending_root']==(board['choice']is not None)
    idx=None;word=[base];laneB=extra.get('b_receipts')
    if n>=2:
        ends=[x['end']for x in options]
        assert all(e.get('terminal') or e['phase']=='PlayerTurnStart'for e in ends)
        prices=lane.compact_values(ends,deck)
        assert all(isfinite(s)and s==q for s,q in zip(prices,l['scores'],strict=True)),('score',step)
        for e,s in zip(ends,prices):
            if e.get('terminal'):
                assert s==e['hp']
                ledger['terminal']+=1
        ledger['quoted']+=n
        eligible=[k for k,x in enumerate(ends)if not x.get('terminal')or x['hp']>0]
        best=max(eligible or range(n),key=lambda k:prices[k])
        answer=best
        if laneB:
            assert not l['has_reference']and laneB['chosen']==best and laneB['actor']==base
            quote,=quote_check([laneB['samples']],keypair(b,step,'actual-intervention'),lane,deck,ledger)
            override=quote is not None and prices[best]-quote>1
            assert laneB['quote']==quote and laneB['applied']==override
            if override:answer+=n
        final=local(l,answer)
        if l['has_reference']or final>=n:
            idx=final%n
            assert l.get('chance_override' if final>=n else 'chosen',l.get('por_replaced'))==idx
            word=options[idx]['actions']
        if not l['has_reference']:assert l['score_only']==final
    if 'c_receipts'in extra:
        e=extra['c_receipts']
        assert not options and 'additional'not in extra and e['actor']==base
        ids=[x['id']for x in e['candidates']]
        means=quote_check([[r for r in e['samples']if r['candidate']==k] for k in ids],
            keypair(b,step,'rep18-chance2-online-C'),lane,deck,ledger)
        assert e['estimates']=={k:q for k,q in zip(ids,means)if q is not None}
        assert ids[0]=='F'
        single=challenge([x['path'][0]for x in e['candidates']],means)
        assert e['chosen']==single and e['applied']==(single!=base)
        word=[single]
    if 'additional'in extra:
        e=extra['additional'];duel='option'in e
        assert (idx is not None)==duel and 2<=len(e['actions'])<=4
        assert e['actions'][0]==word[0]and e['margin']==1
        keys=keypair(b,step,'rep18-chance2-'+('por-contest-v1'if duel else'por-open-v1'))
        assert keys==e['keys']
        if duel:
            admissible={r['reveal_action']for r in l['prefixes']if not r.get('prefix')and 'event'in r}
            assert e['option']==idx and set(e['actions'][1:])<=admissible
        values=([l['scores'][idx]]if duel else [])+quote_check(e['samples'][int(duel):],keys,lane,deck,ledger)
        assert e['values']==values,('quote source',step)
        choice=challenge(e['actions'],values)
        assert e['chosen']==choice,('threshold',step)
        if choice!=word[0]:word=[choice]
    assert word==l.get('f5',{}).get('commit',word),('submission',step)
    barriers=[r['prefix']+[r['reveal_action']]for r in l['prefixes']if 'event'in r]
    assert not any(len(word)>len(x)and word[:len(x)]==x for x in barriers),('reveal',step)
    return word
def replay(p,z):
    w=z['result']['world'];b=z['b'];tape=w['tape']
    entry=prefix(z['case'],p.probe)
    assert entry['prefix']==b
    u=dict(tape=tape,settled=w['settled'][0]['hp'],won=w['status']!='Death')
    p.independent(entry,u)
    assert u['proof']['boundary']['end']==w['ov_end']
    frames=p.probe(**pv.hdr(b),actions=tape,init=True)
    assert frames[0]['detail']==w['audit_root_public']['menu']
    assert frames[0]['board']==w['audit_root_public']['board']
    for j,(step,a,label)in enumerate(w['settled'][0]['actions']):
        assert step==j and a==tape[j] and frames[j]['detail'][a]==label,('binding',j)
    return u,frames
def proof(p,z):
    import poextra,act2_proof
    b=z['b'];w=z['result']['world'];r=z['result']['result']
    n=len(b['prefix'])
    lift=lambda a:[dict(v,step=v['step']+n,entry=v['entry']+n)for v in a]
    data={k:lift(r[k])for k in ['b_receipts','c_receipts']}
    world=dict(tape=b['prefix']+w['tape'],search_log=[dict(x,step=n+x['step'])for x in w['search_log']],
        ov_fights=[dict(w['ov_fights'][0],step=n)])
    index=dict(entries=[[n,b['floor'],b['enc'],b['room'],b['boss'],b['entry']]])
    counts,_=act2_proof.conditional_proof(p.lab,b['seed'],world,data,index,lambda *a:True)
    return dict(count=counts,extra=poextra.certify(p.c.lab.live,w,b['prefix']))

def audit(p,z):
    start=tick()
    b=z['b'];w=z['result']['world']
    u,frames=replay(p,z)
    cold=tick()-start
    ledger=Counter()
    k=('B40'if b['act']==1 else p.c.lab.live.W)if b['room']in ('Elite','Boss')else 'JB'
    lane=p.lab.lanes[k]
    lane.clock=Counter()
    commit=[];extras=group(z)
    for l,index in zip(w['search_log'],decisions(z),strict=True):
        j=l['step']
        word=certify(l,extras[j],b,lane,frames,ledger)
        assert word==index['commit'][0]
        commit+=word
    assert commit==w['tape']
    post=proof(p,z)
    return dict(native=u,frames=frames,ledger=ledger,conditional=post,cold=cold,total=tick()-start)
def run(name,modes,out,case=''):
    guard(True);setup()
    with closing(pv.Verify())as p:
        for f in sorted((W/name/modes[0]).glob('*.gz')):
            if case and f.stem!=case:continue
            for mode in modes:
                z=get(W/name/mode/f.name)
                print(mode,f.stem,end=' ',flush=True)
                report=audit(p,z)
                print(report['native']['settled'],report['ledger']['quoted'],flush=True)
                record(W/out/mode/f.name,report)
        record(HOST/(out+'.json'),dict(host=p.dir.name,loaded=p.c.lab.proc_events))
if __name__=='__main__':run(*sys.argv[1:])
