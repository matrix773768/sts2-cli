"""Cold verification of effective releases and full per-floor membership. No new proposals."""
from current import *
from concurrent.futures import ProcessPoolExecutor
import gc
from itertools import combinations
def setup():
    global reader,meta,labels,loc
    gc.disable();reader=Independent()
    reader.binary=open_pin(read(Z/'build/readback.json')['binary'])
    meta=read(Z/'index.json');loc={k:i for i,k in enumerate(meta['names'])}
    labels=read(Z/'bank.json')['rules']['combos']
def chunk(arg):
    j,r,main,roles=arg
    records=load(r)['rows'];manifest=load(main)
    assert len(records)==len(manifest)==len(roles)==512
    wires=[];h=[];stats=Counter();notes=[]
    sz=np.zeros((2048,31),np.uint8);lv=np.zeros_like(sz);sm=np.zeros_like(sz)
    first=np.zeros((len(loc),2048),np.uint8);donors=np.zeros((512,31),np.uint64);ty=np.zeros((512,31),np.uint8)
    for v,(g,m) in enumerate(zip(records,manifest)):
        i=j*512+v
        assert g['group']==i and g['main']==roles[v]
        chosen=g['proposals'][ARMS.index(roles[v])]
        assert m==[i,roles[v],j,v,[b[-2] for b in chosen['snaps']]]
        screens=reader.roll(g)
        for q in screens:donors[v,q[3]]=int(q[0],16);ty[v,q[3]]=q[4]+1
        for p,arm in enumerate(g['proposals']):
            k=4*v+p
            assert arm['arm']==ARMS[p]
            stats.update(reader.check(g,arm,screens))
            for start in set(INIT):first[loc[start],k]=1
            n=11;upgrades=smith=0
            for screen,tx in zip(screens,arm['ops']):
                fl=screen[3]
                for uid,code in tx[-1]:
                    if screen[4]==2:smith+=1
                    else:n+=1
                    fact=reader.cards[code];idx=loc[fact['name']]
                    if not first[idx,k]:first[idx,k]=fl
                    upgrades+=fact['level']
                sz[k,fl]=n;lv[k,fl]=upgrades;sm[k,fl]=smith
            for snap in arm['snaps']:
                f=snap[1];words=[reader.facts[code] for code in snap[8]]
                # Recompute equivalence classes with independent multisets.
                items=[tuple(x) for x in words];bag=tuple(sorted(Counter(items).items()))
                a=hashlib.blake2b(packed(bag),digest_size=20).digest()
                b=hashlib.blake2b(packed(words),digest_size=20).digest()
                h.append((f,p,roles[v]==ARMS[p],a,b))
                if f!=16:wires.append(snap)
                if f==30:
                    names={q[0] for q in items}-set(INIT)
                    combos=set()
                    for x,y in labels.values():
                        combos.update(tuple(sorted((a0,b0))) for a0 in names.intersection(x) for b0 in names.intersection(y) if a0!=b0)
                    stats[ARMS[p]]+=len(combos)
    issues,proof=reader.gate(wires)
    assert not issues,issues[:3]
    stats['readbacks']+=len(wires)
    return stats,proof,h,dict(n=sz,level=lv,smith=sm,origin=donors,types=ty,first=first)
def verify():
    index=read(Z/'index.json');release=load(index['groups'])
    with np.load(open_pin(index['components'])) as ref:columns={k:ref[k] for k in ref.files}
    result=Counter();signatures=[];roles=audit.roles(index['n']);hs=defaultdict(set);oh=defaultdict(set)
    assert len(release['parts'])==len(index['parts'])==128
    observed=set();used=set()
    with ProcessPoolExecutor(5,initializer=setup) as pool:
        args=[(j,r,index['parts'][j],roles[512*j:512*(j+1)]) for j,r in enumerate(release['parts'])]
        for j,(c,signature,h,arrays) in enumerate(pool.map(chunk,args)):
            result.update(c);signatures.append(signature)
            for key,arr in arrays.items():
                m=512 if key in ('types','origin') else 2048
                region=slice(j*m,(j+1)*m);block=columns[key][:,region] if key=='first' else columns[key][region]
                assert np.array_equal(block,arr),key
            for f,p,primary,a,b in h:
                for arm in ['all',ARMS[p]]+(['main'] if primary else []):
                    hs[f,arm].add(a);oh[f,arm].add(b)
            if j%16==0:print(j,result['steps'],result['readbacks'],flush=True)
    assert result['steps']==6204332 and result['readbacks']==524288
    with (L/'unique.csv').open(encoding='utf8') as f:
        for line in csv.DictReader(f):
            k=int(line['floor']),line['arm']
            assert len(hs[k])==int(line['canonical']) and len(oh[k])==int(line['ordered'])
    with (L/'coverage.csv').open(encoding='utf8') as f:
        for line in csv.DictReader(f):
            if line['arm'] in ARMS and line['floor']=='30':
                assert float(line['tag_pairs'])*65536==result[line['arm']]
    assert np.array_equal(np.flatnonzero(columns['main']),[4*j+ARMS.index(k) for j,k in enumerate(roles)])
    hold={i for i,*_ in release['hold']}
    assert set(np.flatnonzero(columns['quarantine']))==hold
    for i,t,u,at in release['hold']:
        f=columns['quarantine'][i];assert columns['origin'][i,f]==int(u,16)
    assert columns['native'][:,0].all() and np.array_equal(columns['native'][:,1]==0,np.repeat(columns['quarantine']>0,4))
    for i in index['disjoint']:
        ids=set(map(int,columns['origin'][i]))-{0}
        assert not used.intersection(ids);used.update(ids)
    assert len(set(np.unique(columns['origin']))-{0})==index['donors']
    return dict(verified=True,totals=result,proofs=signatures,index=pin(Z/'index.json'),binary=pin(Z/'build/readback.json'),
                valid=int(columns['native'].sum()),hold=len(hold),calibrated_screens=int((columns['types']>0).sum()))
def main():
    if not __debug__:raise RuntimeError('assertions required')
    if sys.argv[1:]==['--all']:
        assert verify()==read(L/'review.json');print('verified')
    else:
        safe();info=verify();emit('review.json',info)
        print(info['totals'],info['hold'],info['valid'])
if __name__=='__main__':main()
