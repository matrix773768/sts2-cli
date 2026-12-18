"""Link two immutable training-domain rosters before looking at any candidate battles."""
from cd import *
import gc
from concurrent.futures import ProcessPoolExecutor
def pairings(names,rules):
    return {k:sorted([[a,b] for a in set(l)&names for b in set(r)&names if a!=b])
            for k,(l,r) in rules.items() if set(l)&names and set(r)&names}
def setup():
    global rules,facts
    gc.disable()
    meta=read(U/'bank.json');rules=meta['rules']['combos']
    facts=[[v[k] for k in ('name','level','ench','cost','base')]+[int(v['x'])] for v in meta['cards']]
def part(t):
    j,p,ids,removed=t;safe()
    path=Z/'synthetic'/f'{j:03}.json.gz'
    if path.exists():return pin(path)
    rows=[]
    for g,donors in zip(load(p)['rows'],ids,strict=True):
        i=g['group']
        if i in removed:continue
        h={}
        for a,v in zip(FOUR,g['proposals'],strict=True):
            assert v['arm']==a
            s=v['snaps'][2];deck=[facts[c] for c in s[8]]
            assert s[:2]==[2,30] and sig(sorted(deck))==s[-2] and sig(deck)==s[-1]
            h[a]=[s[-2],s[-1],s[3],s[8],pairings({v[0] for v in deck},rules)]
        rows.append([i,sorted({f'{int(d):016x}' for d in donors if d}),h])
    return put(path,dict(ref=p,rows=rows))
def main():
    safe();setup();t0=time.perf_counter()
    idx=read(U/'index.json');pool=load(idx['groups'])
    assert idx['groups']==pin(U/'pool.json') and pool['pricing']==pin(U/'pricing.json')
    bad={w[0] for w in pool['hold']}
    assert len(bad)==106 and 2950 in bad and 14644 not in bad
    fixed=load(pool['parts'][14644//512])['rows'][14644%512]
    assert 'revised/' in pool['parts'][14644//512]['path'] and fixed['proposals'][3]['ops'][25][:5]==[4,63,152,72,80]
    with np.load(open_pin(idx['components'])) as ar:
        assert set(map(int,np.flatnonzero(ar['quarantine'])))==bad
        src=ar['origin'];assert all(ar['native'][:,1]==np.repeat(ar['quarantine']==0,4))
    with ProcessPoolExecutor(4,initializer=setup) as ex:
        refs=list(ex.map(part,[(j,p,src[j*512:j*512+512],bad) for j,p in enumerate(pool['parts'])]))
    print('read all',time.perf_counter()-t0,flush=True)
    shapes={v[0]:v[-1] for v in facts}
    hist={};tab=[];check=Counter();support=Counter();seen=set();ids=set();unknown=Counter()
    for p in read(U/'sources.json')['parts']:
        for u,a,i,f,deck,gold,c,partial in load(p)['natural']:
            if (a,f)==(2,30):
                assert u not in hist;hist[u]=(i,deck)
    for j,p in enumerate(read(Z/'stock.json')['refs']):
        safe()
        for n,r in enumerate(load(p)):
            u=r['id'];assert u not in ids and (r['seed'],r['start']) not in seen
            seen.add((r['seed'],r['start']));ids.add(u)
            deck=[];simple=[];flags=set()
            for card in r['public']['deck']:
                k=card['kind'];lv=card['level'];c=card['cost'];base=card['base_cost']
                ench=','.join(e+'='+str(v) for e,v in card['enchantments'])
                simple.append([k,lv,c,base]);deck.append([k,lv,ench,c,base,shapes.get(k,-1)])
                if ench:flags.add('ench')
                if k not in shapes:unknown[k]+=1;flags.add('outside_catalog')
                if c!=base or card['cost_modifiers']:flags.add('cost')
                if lv>1:flags.add('multi')
                if card['variables'] or card['affliction']!='None':flags.add('special')
            if u not in hist:check['unlinked']+=1
            else:
                step,old=hist[u];check['linked']+=1;check['delta_'+str(r['start']-step)]+=1
                if old==simple:check['ordered_same']+=1
                if sorted(old)==sorted(simple):check['canonical_same']+=1
            pack=pairings({row[0] for row in deck},rules)
            support.update(flags);support.update(k for k in pack if pack[k])
            tab.append([u,j,n,sig(sorted(deck)),sig(deck),pack,sorted(flags),r['floor']])
    check['historical_only']=len(set(hist)-ids)
    print('linked',check,support,unknown,flush=True)
    nr=stable(Z/'natural.json.gz',tab);assert len(tab)==len(hist)==24628
    allhash=set();syn=[];count=Counter()
    for j,p in enumerate(refs):
        for n,(i,donors,h) in enumerate(load(p)['rows']):
            masks=[]
            for a in FOUR:
                u,_,_,_,packs=h[a];allhash.add(u)
                masks.append([u,packs])
                count.update(a+'_'+k for k,x in packs.items() if x)
            syn.append([i,j,n,masks])
    print('synthetic',len(syn),len(allhash),count,flush=True)
    assert len(syn)==65430 and len(allhash)==250882
    result=dict(stock=pin(Z/'stock.json'),eligible=nr,groups=stable(Z/'all.json.gz',syn),parts=refs,outer=pin(U/'index.json'),
          rules=rules,linked=check,support=support,missing=unknown,synthetic=count,distinct=len(allhash),elapsed=time.perf_counter()-t0)
    print(put(Z/'roster.json',result),flush=True)
if __name__=='__main__':main()
