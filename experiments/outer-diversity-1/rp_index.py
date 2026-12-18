"""Columnar exact-floor and first-occurrence index. Source keys include every donor up to query time."""
from sampler import *
import gc
def main():
    safe();gc.disable()
    bank=Bank();meta=read(Z/'pool.json');test=read(Z/'main-test.json')
    n=load(meta['lock'])['n'];names=sorted(set(x['name'] for x in bank.cards));idx={x:j for j,x in enumerate(names)}
    key=[idx[x['name']] for x in bank.cards];up=[int(x['level']>0) for x in bank.cards]
    origin=np.zeros((n,31),dtype=np.uint64);types=np.zeros((n,31),dtype=np.uint8)
    count=np.zeros((n*4,31),dtype=np.uint8);lev=np.zeros_like(count);smith=np.zeros_like(count)
    first=np.zeros((len(names),n*4),dtype=np.uint8);primary=np.zeros(n*4,dtype=np.uint8)
    for token in bank.start:first[key[token],:]=1
    locked=set();eligible=[];seen=Counter();refs=[];hashes=defaultdict(set);ordered=defaultdict(set)
    times=Counter();flags=np.ones((n*4,2),dtype=np.uint8);pairs=0;selected=Counter()
    hold={}
    for i,t,u,j in meta['hold']:hold[i]=min(t,hold.get(i,100))
    quarantine=np.zeros(n,dtype=np.uint8)
    for (g,arm,floor),why in test['issues']:flags[g*4+ARMS.index(arm),int(floor==30)]=0
    group_sets=set()
    for p,r in enumerate(meta['parts']):
        safe();chunk=load(r)['rows'];balances=[];overlap=0
        for g in chunk:
            i=g['group'];events=g['events'];menu=[bank.get(o) for o,v,pause in events]
            floors=[];donors=set()
            for row in menu:
                uid,t,a,f,kind,opts,sk,part,local=row
                assert f not in floors;floors.append(f);donors.add(uid)
                origin[i,f]=int(uid,16);types[i,f]=kind+1
                seen[uid]+=1
            if donors.isdisjoint(locked):eligible.append(i);locked.update(donors)
            if i in hold:
                quarantine[i]=floors[hold[i]]
                assert quarantine[i]>16
                flags[i*4:i*4+4,1]=0
            times['within_sequence_repeat']+=len(donors)!=len(menu)
            group_sets.add(sig(g['events']))
            pos=ARMS.index(g['main']);primary[i*4+pos]=1;selected[g['main']]+=1
            balances.append([i,g['main'],p,i%512,[s[-2] for s in g['proposals'][pos]['snaps']]])
            for j,proposal in enumerate(g['proposals']):
                row=i*4+j;size=11;upgrades=0;changes=0
                for f,tx,q in zip(floors,proposal['ops'],menu):
                    if q[4]==2 and tx[0]>=0:upgrades+=1;changes+=1
                    else:
                        for instance,card in tx[5]:
                            size+=1;upgrades+=up[card]
                            if not first[key[card],row]:first[key[card],row]=f
                    count[row,f]=size;lev[row,f]=upgrades;smith[row,f]=changes
                for act,f,t,gold,spent,buy,skip,nu,deck,h,h2 in proposal['snaps']:
                    assert count[row,f]==len(deck) and lev[row,f]==sum(up[x] for x in deck) and smith[row,f]==nu
                    for tag in ('all',ARMS[j],*(['main'] if j==pos else [])):
                        hashes[f,tag].add(h);ordered[f,tag].add(h2)
            for ix,f in enumerate((15,16,30)):
                times[f'unique_within_{f}']+=len({v['snaps'][ix][-2] for v in g['proposals']})
        refs.append(dump(Z/'balanced'/f'{p:04}.json.gz',balances))
        if p%20==0:print(p,len(seen),len(eligible),free(),flush=True)
    assert len(group_sets)==n and all(v==n//4 for v in selected.values())
    uniq=[dict(floor=f,arm=tag,rows=(n*4 if tag=='all' else n),canonical=len(hs),ordered=len(ordered[f,tag]))
          for (f,tag),hs in sorted(hashes.items())]
    table('unique.csv',uniq)
    hist=Counter(seen.values())
    table('reuse.csv',[dict(occurrences=k,donors=v) for k,v in sorted(hist.items())])
    path=Z/'index.npz';arrays=dict(n=count,level=lev,smith=smith,first=first,main=primary,origin=origin,types=types,native=flags,quarantine=quarantine)
    if path.exists():
        with np.load(path) as old:
            for k,a in arrays.items():assert np.array_equal(old[k],a)
    else:put_np(path,**arrays)
    out=dict(components=pin(path),parts=refs,names=names,n=n,donors=len(seen),uses=sum(seen.values()),
             donor_max=max(seen.values()),disjoint=eligible,distinct_sequences=len(group_sets),
             diagnostics=times,allocation=selected,groups=pin(Z/'pool.json'),audit=pin(Z/'main-test.json'))
    print(len(eligible),len(seen),times,uniq[-2:],dump(Z/'index.json',out),flush=True)
if __name__=='__main__':main()
