"""Equal opportunity counts for breadth comparisons. Separate card-level and name-pair support."""
from diversity import *
from itertools import combinations
import random,gc
def main():
    safe();gc.disable()
    source=read(Z/'sources.json');b=read(Z/'bank.json');cards=b['cards'];names=[x['name'] for x in cards]
    initial=set(INIT);hist=defaultdict(Counter);seen=defaultdict(set);byk=Counter();exposures=Counter()
    def add(key,ns):
        ns=sorted(set(ns)-initial)
        hist[key].update(combinations(ns,2));seen[key].update(ns);byk[key]+=1
    for p in source['parts']:
        for uid,a,i,f,deck,gold,c,partial in load(p)['natural']:
            if (a,f) in ((1,16),(2,30)):add((f,'historical'),[r[0] for r in deck])
    hold=set(x[0] for x in read(Z/'pool.json')['hold'])
    draw={f:set(random.Random(26121857+f).sample([i for i in range(65536) if f==16 or i not in hold],byk[f,'historical'])) for f in (16,30)}
    anonymous=Counter()
    for ref in read(Z/'pool.json')['parts']:
        safe()
        for g in load(ref)['rows']:
            i=g['group']
            for j,f in ((1,16),(2,30)):
                if i not in draw[f]:continue
                for p in g['proposals']:
                    ids=[names[k] for k in p['snaps'][j][8]]
                    add((f,p['arm']),ids)
                    if p['arm']==g['main']:add((f,'main'),ids)
    result=[]
    for (f,arm),counter in sorted(hist.items()):
        ref=hist[f,'historical'];unique=counter.keys()-ref.keys();miss=ref.keys()-counter.keys()
        result.append(dict(floor=f,arm=arm,n=byk[f,arm],ids=len(seen[f,arm]),pairs=len(counter),
            ge10=sum(n>=10 for n in counter.values()),once=sum(n==1 for n in counter.values()),
            both=len(counter.keys()&ref.keys()),absent_in_history=len(unique),missing_vs_history=len(miss),
            history_only_ge10=sum(ref[k]>=10 for k in miss),new_ge10=sum(counter[k]>=10 for k in unique),
            top100_mass=sum(n for k,n in counter.most_common(100))/sum(counter.values())))
    table('equal_size.csv',result)
    print(dump(Z/'equal_size.json',dict(selected={f:sorted(a) for f,a in draw.items()},source=pin(Z/'pool.json'))))
if __name__=='__main__':main()
