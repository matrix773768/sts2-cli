from cards import *
from concurrent.futures import ProcessPoolExecutor
def decisions(a,rs,j,n):
    decisions=[];w=a['world'];quotes={v['step']:v for v in a['info']['b_receipts']}
    for v in w['search_log']:
        t=v['step'];r=rs[t];b=quotes.get(t,{})
        o=v['options'];m=len(o);scores=v.get('scores')
        assert all(p is not None for p in r['paths']),(j,n,t,'binding')
        ids=[{tuple(c[1:]) for c in p} for p in r['paths']]
        assert len(ids)==len(o)+len(v['prefixes'])
        offered=ids[:m];bar=ids[m:];ls=legal(r)
        top=b.get('chosen',v.get('chosen',v.get('score_only')))
        final=v.get('ending_recovery',{}).get('executed',v.get('chosen',v.get('chance_override')))
        eligible=[i for i,q in enumerate(o) if not q['end'].get('terminal') or q['end']['hp']>0] or list(range(m))
        if scores:
            assert len(scores)==m and top==max(eligible,key=scores.__getitem__),(j,n,t,top,scores)
        else:assert top is None and final is None
        if final is not None:
            path=o[final]['actions']
            assert path==w['tape'][t:t+len(path)]
            assert {play(x) for x in rs[t:t+len(path)]}-{None}==ids[final]
        else:
            path=[r['raw']];assert r['raw']==v['actor']
        for c in sorted(set(ls.values()).union(*ids)):
            g=groups(c)
            if not g:continue
            pos=[i for i in eligible if c in offered[i]]
            neg=[i for i in eligible if c not in offered[i]]
            dual=bool(pos and neg and scores)
            used=c in ids[final] if final is not None else c==play(r)
            rec=dict(step=t,card=list(c),tags=g,legal=c in ls.values(),barrier=any(c in h for h in bar),
                  appears=any(c in h for h in offered),option=bool(pos),other=bool(neg),scored=bool(pos and scores),dual=dual,
                  actor=ls.get(v['actor'])==c,top=top,top_use=top in pos if scores else None,
                  quote=b.get('quote'),applied=b.get('applied'),deploy=final,used=used,first=play(r)==c,
                  turn=r['turn'],hp=r['hp'],energy=r['energy'],raw=r['raw'])
            decisions.append(rec)
            if not rec['legal'] or n!=W:continue
            group=g[0];k=c[0]
            if dual and final is not None and group!='control':
                alt=max(neg if used else pos,key=lambda i:(scores[i],-i))
                rec.update(window='menu',current=path,alternative=o[alt]['actions'],alt=alt,
                           delta_hat=scores[alt]-scores[final],use_now=used)
            else:
                use=play(r)==c
                if group=='control':
                    # Strict first-action comparison between basic attack and basic block.
                    if not play(r) or play(r)[0] not in CTRL:continue
                    ls0={i:h for i,h in ls.items() if h[0] in CTRL and h[0]!=play(r)[0]}
                    ix=[i for i,h in ls0.items() if use or h==c]
                else:
                    ix=[i for i,h in ls.items() if (c==h)!=use]
                    if use and not ix:ix=[i for i,name in enumerate(r['menu']) if name=='EndTurn']
                if not ix:continue
                best=lambda raw:max([scores[i] for i,x in enumerate(o) if scores and x['actions'][0]==raw],default=None)
                alt=max(ix,key=lambda i:(best(i) if best(i)!=None else -1e8,-i))
                rec.update(window='first',current=[r['raw']],alternative=[alt],alt=None,delta_hat=None,use_now=use,
                           reason='basic' if group=='control' else 'dual_actor' if dual else 'barrier' if rec['barrier'] else 'one_side' if pos else 'absent')
            rec['direction']='reverse' if rec['use_now'] else 'forward'
            rec['rank']=sig(['CE0-opportunity-v1',j,t,list(c)])
    return decisions
def build(ref):
    safe();d0=fast(ref);j=d0['j'];a=fast(d0['world'])['a'];data={}
    for n,rs in d0['rows'].items():data[n]=decisions(a[n],rs,j,n)
    result=dict(j=j,seed=d0['seed'],trace=ref,opportunities=data)
    return result
def select(fights,phase):
    plan=read(Z/'scale.json');quota=plan['quota'] if phase=='main' else dict(power=4,control=1,draw=2,strength=1)
    chosen=[];seen=set();offer=defaultdict(list)
    order=('power','strength','draw','control')
    for f in fights:
        for r in f['opportunities'][W]:
            if 'window' in r:offer[r['tags'][0]].append((r,f))
    def take(g,d,count):
        for r,f in sorted(offer[g],key=lambda item:(item[0]['window']!='menu',item[0]['rank'])):
            if count<=0:break
            if f['seed'] in seen or (d and r['direction']!=d):continue
            seen.add(f['seed'])
            chosen.append(dict(id=r['rank'][:16],seed=f['seed'],j=f['j'],trace=f['trace'],group=g,**r))
            count-=1
    for g in order:
        q=quota[g];target=len(chosen)+q
        take(g,'forward',q-q//4);take(g,'reverse',target-len(chosen));take(g,None,target-len(chosen))
    for g in order:take(g,None,sum(quota.values())-len(chosen))
    assert len(chosen)==len(seen)==sum(quota.values())
    return chosen
def main(phase):
    base=Z/phase;trace=base/'routes.json'
    refs=read(trace)['refs']
    with ProcessPoolExecutor(3) as pool:
        fights=list(pool.map(build,refs,chunksize=10))
    chosen=select(fights,phase)
    print(Counter((v['group'],v['direction'],v['window']) for v in chosen))
    evidence=stable(base/'opportunities.json.gz',fights)
    print(stable(base/'allocation.json',dict(phase=phase,code=sha(Path(__file__)),routes=pin(trace),opportunities=evidence,
        plan=pin(Z/'scale.json'),roots=chosen)),flush=True)
if __name__=='__main__':main(sys.argv[1])
