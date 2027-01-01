"""Offline data production. Store labels separately from deployment input."""
from lab12 import *
from solve12 import *
from native12 import moves,Probe
def calc(group):
    guard()
    t=time.monotonic();c=Counter();by=defaultdict(Counter);examples=[];seen=set()
    for p in sorted((W/'natural'/group).glob('*')):
        v=read(p)
        for r in v['records']:
            n=r['nodes'];b=n[0]['b']
            root=sig(b)
            if root in seen:continue
            seen.add(root)
            qs=queries(r['c'])
            a=evaluate(n,qs,r['trunc'])
            paths,used,plays,lost,legal,stops=expand(n)
            multi=0;disc=0;three=0
            for j,(q,u)in enumerate(zip(qs,a)):
                by[j][u['status']]+=1
                if u['status']!='solved':continue
                if 0 in u['hits']:continue
                if min(plays[i]for i in u['hits'])>=3:three=1
                good={paths[i][0]for i in u['hits']}
                if len(good)<len(legal.get(0,[])):
                    disc=1
                    if min(len(paths[i])for i in u['hits'])>=2:multi=1
            c.update(discriminative=disc,multi=multi,three=three,pending=any(x.get('b',{}).get('choice')for x in n),
                kills=any(x.get('end',0)>0 for x in n),states=1,queries=len(a),edges=len(n)-1)
            examples.append(dict(id=v['id'],donor=v['donor'],start=r['start'],root=root,c=sig(r['c']),rows=a))
        if len(seen)%100==0:guard(False)
    duration=time.monotonic()-t
    print(group,c,duration,flush=True)
    print('solved',[(j,x['solved'],x['impossible'],x['unknown'])for j,x in by.items()],flush=True)
    save(W/f'labels/{group}.gz',examples)
    save(W/f'cost/{group}_query_{time.time_ns()}.json',dict(count=c,seconds=duration,by=by))
def variance():
    import source11 as src
    from swap_f6 import paired
    src.h.setup()
    lookup=defaultdict(list);observed=[];s=time.monotonic()
    with closing(Probe())as probe,closing(src.h.port.Paired())as obs:
        for p in sorted((W/'trials/variance').glob('*')):
            v=read(p);r=v['r'];k=r['id'];b=src.entry(read(old.H/'index.json')[k])
            for row in v['rows']:
                at=len(r['prefix']);u=row['key']
                out=probe(k,row['tape'],fork=[at,u])
                assert out['end']==row['hp']
                f=paired(obs,b,row['tape'],at,u)
                assert f[-1]['settled']==row['hp']
                z=next((a for a in out['trail']if a['i']==at),None)
                key=sig(z['cuts'][0][0])if z and z['cuts'] else None
                if key and key==r['root']:lookup[key].append([u,row['hp']])
                observed.append([p.stem,key,u,sig(row['tape']),row['hp']])
    print('V',len(observed),len(lookup),Counter(len(x)for x in lookup.values()),time.monotonic()-s)
    save(W/'variance.gz',dict(records=observed,groups=lookup))
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
