"""Descriptive coverage only. Within-opportunity pairs; no cross-arm independence assumption."""
from diversity import *
from itertools import combinations
from concurrent.futures import ProcessPoolExecutor
import math,gc
class Summary:
    def __init__(self,arm,stage):
        self.name=arm;self.f=stage;self.c=Counter();self.v=Counter();self.pairs=Counter();self.mech=Counter()
        self.other=Counter();self.tags=Counter()
    def add(self,r,disjoint):
        self.c['count']+=1
        for k,x in zip(measures,r['stats']):self.c[k]+=x
        self.v.update(r['names']);self.pairs.update(r['pairs'])
        if disjoint:self.other.update(r['pairs'])
        self.tags.update(r['themes'])
        self.mech.update(r['mechanisms'])
    def result(self):
        n=self.c['count'];s=sum(self.pairs.values())
        return dict(arm=self.name,floor=self.f,n=n,**{k:self.c[k]/n for k in measures},
            ids=len(self.v),unlabelled_ids=len(self.v.keys()-labelled),pairs=len(self.pairs),
            pair_once=sum(v==1 for v in self.pairs.values()),pair_ge10=sum(v>=10 for v in self.pairs.values()),
            pair_ge100=sum(v>=100 for v in self.pairs.values()),top100=sum(x for _,x in self.pairs.most_common(100))/s,
            disjoint_pairs=len(self.other),disjoint_ge10=sum(v>=10 for v in self.other.values()),
            skip_rate=self.c['skips']/self.c['rewards'],buy_rate=self.c['buys']/self.c['shops'])
measures=('size','up','smith','buys','shops','skips','rewards','gold','mean_nonnegative_cost','zero','rare','unlabelled',
          'pairs_per_deck','tag_pairs','families','ge2','no_cost','rarity_missing')
def config():
    global labels,labelled,info,rarity,tag_lookup,armed,skipset,all_names,num,ns,combo_set
    b=read(Z/'bank.json');info=b['cards']
    rarity={r['name']:r['rarity'] for r in info}
    labels=b['rules']['combos'];labelled=set().union(*(set(x+y) for x,y in labels.values()))
    all_names=sorted(rarity);num={name:j for j,name in enumerate(all_names)};ns=len(num)
    tag_lookup=defaultdict(list);combo_set=defaultdict(set)
    for name,(left,right) in labels.items():
        for a in left:
            for b in right:
                if a==b:continue
                i,j=sorted((num[a],num[b]));combo_set[i*ns+j].add(name)
    skipset=set(INIT)
    for family,(left,right) in labels.items():
        for tag in set(left+right):tag_lookup[tag].append(family)
def features(cards,up,smith,buys,shops,skips,rewards,gold):
    # Exclude all starter names from unordered pair statistics.
    names={k for k,cost in cards if k not in skipset}
    keys=sorted(num[k] for k in names if k in num)
    pairs=[i*ns+j for i,j in combinations(keys,2)]
    combos=[k for k in pairs if k in combo_set];fam=set();any_role=set()
    for k in combos:fam.update(combo_set[k])
    for k in names:any_role.update(tag_lookup.get(k,()))
    costs=[c for x,c in cards if c>=0]
    stats=[len(cards),up,smith,buys,shops,skips,rewards,gold,sum(costs)/max(1,len(costs)),costs.count(0),
           sum(rarity.get(k)=='Rare' for k,_ in cards),len(names-labelled),len(pairs),len(combos),len(fam),
           int(len(combos)>=2),len(cards)-len(costs),sum(k not in rarity for k,_ in cards)]
    return dict(names=names,pairs=pairs,stats=stats,themes=any_role,mechanisms=fam)
def synthetic(item):
    fl,arm,disjoint,hold=item;config();gc.disable()
    few=set(disjoint);bad=set(hold)
    root=read(Z/'pool.json');summary=Summary(arm,fl);clean=Summary(arm,fl)
    xy=[];ai=ARMS.index(arm) if arm in ARMS else None
    for ref in root['parts']:
        safe()
        for group in load(ref)['rows']:
            i=group['group'];p=group['proposals'][ai if ai!=None else ARMS.index(group['main'])]
            act,f,t,gold,spent,buys,skips,smith,deck,_,_=p['snaps'][1 if fl==16 else 2]
            assert f==fl
            rewards=sum(pay>0 for _,pay,_ in group['events'][:t+1]);shops=t+1-rewards-2*act
            fs=features([(info[k]['name'],info[k]['cost']) for k in deck],sum(info[k]['level'] for k in deck),
                        smith,buys,shops,skips,rewards,gold)
            summary.add(fs,i in few)
            if fl==16 or i not in bad:clean.add(fs,i in few)
            if arm!='main':xy.append([fs['stats'][j] for j in (0,10,12,13,14)])
    return summary,clean,np.array(xy)
def natural():
    config();summary={a:Summary('historical',a) for a in (16,30)}
    prefix={a:Summary('historical_last',a) for a in (16,30)}
    for ref in read(Z/'sources.json')['parts']:
        safe()
        for uid,a,t,f,deck,gold,c,partial in load(ref)['natural']:
            fl=16 if a==1 else 30
            # Combine the earlier act's counters when measuring cumulative exposure.
            if a==1:current=uid;earlier=Counter(c)
            else:
                assert current==uid
                earlier.update(c)
            fs=features([(k,cost) for k,lv,cost,_ in deck],sum(lv>0 for k,lv,cost,_ in deck),earlier['smith'],
                        earlier['buys'],earlier['shops'],earlier['skip'],earlier['reward'],gold)
            prefix[fl].add(fs,False)
            if f==fl:summary[fl].add(fs,False)
    return summary,prefix
def main():
    safe();config();index=read(Z/'index.json');dis=index['disjoint']
    hold=sorted({r[0] for r in read(Z/'pool.json')['hold']})
    few=set(dis);good=[j for j in dis if j not in hold]
    jobs=[(f,a,dis,hold) for f in (16,30) for a in (*ARMS,'main')]
    stats=[];clean=[];pairs=[];themes=[];hist=[];feat={};start=time.perf_counter()
    with ProcessPoolExecutor(5) as pool:
        results=[pool.submit(synthetic,j) for j in jobs]
        reference,prefix=natural()
        for j,job in enumerate(results):
            x,y,xy=job.result()
            feat[x.f,x.name]=x,xy
            stats.append(x.result());clean.append(y.result())
            print(j,x.name,round(time.perf_counter()-start,2),free(),flush=True)
    tone=[];diff=[];allpairs=[]
    for f in (16,30):
        ref=reference[f];stats+=[ref.result(),prefix[f].result()]
        for name,x,y in [('persistent-iid','persistent','iid'),('open-persistent','open','persistent')]:
            raw=feat[f,x][1]-feat[f,y][1]
            for src,sub in [('groups',raw),('separate_donors',raw[good])]:
                for j,label in enumerate(('size','rare','all_pairs','tag_pairs','families')):
                    v=sub[:,j];m=v.mean();err=1.96*v.std(ddof=1)/math.sqrt(len(v))
                    diff.append(dict(floor=f,pair=name,scope=src,metric=label,n=len(v),delta=m,lo=m-err,hi=m+err))
        for arm in (*ARMS,'main','historical'):
            x=feat[f,arm][0] if arm!='historical' else ref
            n=x.c['count']
            for tag in labels:
                themes.append(dict(floor=f,arm=arm,tag=tag,n=n,any_role=x.tags[tag],complement=x.mech[tag]))
            for k in sorted(x.v.keys()|ref.v.keys()):
                hist.append(dict(floor=f,arm=arm,card=k,n=n,count=x.v[k],reference=ref.v[k],ref_n=ref.c['count'],
                     diff_pp=100*(x.v[k]/n-ref.v[k]/ref.c['count'])))
        pool=[feat[f,k][0] for k in (*ARMS,'main')]+[ref]
        for k in sorted(set().union(*(x.pairs.keys() for x in pool))):
            a,b=divmod(k,ns)
            allpairs.append([f,all_names[a],all_names[b],*[x.pairs[k] for x in pool],*[x.other[k] for x in pool[:-1]]])
    table('coverage.csv',stats);table('screened.csv',clean);table('paired.csv',diff);table('mechanisms.csv',themes)
    table('frequencies.csv',hist)
    table('deviations.csv',[r for f in (16,30) for a in (*ARMS,'main') for r in sorted([s for s in hist if s['floor']==f and s['arm']==a],
          key=lambda s:-abs(s['diff_pp']))[:12]])
    emit('pairs.json.gz',dict(columns=['floor','a','b',*ARMS,'main','historical',*[k+'_separate' for k in (*ARMS,'main')]],rows=allpairs))
    print(dump(Z/'metrics.json',dict(coverage=stats,disjoint=len(dis),disjoint_clean=len(good),inputs=pin(Z/'index.json'))))
if __name__=='__main__':main()
