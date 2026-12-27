"""Audit saved labels using the separate pre-NNUE-3 policy reader.
All accepted exact values are reconstructed from slot multiplicities in Python."""
from allocate4 import *
from fractions import Fraction
def exact(xs):
    den,n=next(xs),next(xs)
    total=Fraction()
    mass=0
    for _ in range(n):
        w,c=next(xs),next(xs)
        assert w>0 and c>=-1
        mass+=w
        if c>=0:total+=w*(c+exact(xs))
    assert mass==den
    return total/den
def part(label,limit):
    spec=get(f'labels/{label}/spec.gz')
    ms,vs,(_,dev),src=data()
    dev=set(dev)
    ids={m:(mask or (1<<len(ms[m]['f']))-1,n) for m,mask,n in spec['requests']}
    assert len(ids)==len(spec['requests'])
    exact_only=label in ('x0','x1')
    take=set(sorted(ids,key=lambda j:number('cold-sample4',j))[:limit])
    keep=[];totals=Counter()
    for record in records(label):
        idx=record['i']
        lookup={int(j):mid for j,mid in record['ids'].items()}
        mm={};expected={}
        for j,ix,pathcode,length,fee,price,a,b,c,*ys in record['Y']:
            mid=lookup[j]
            m=ms[mid]
            q,word,l,f=m['f'][ix]
            assert (word,l,f)==(pathcode,length,fee) and m['i']==idx and m['j']==j
            mask,n=ids[mid]
            assert mask>>ix&1 and len(ys)==(0 if q<0 else n*(1+int(bool(spec['pair']))))
            assert min(ys,default=0)>=-1 and price>=1000*fee
            assert (mid in dev)==bool(m['split'])
            if label.startswith(('B','Rand','Focus','Only')):assert m['split']==0
            if label.startswith(('ref','x','pilotA','pilotB','pilotC','pilotD')):assert m['split']==1
            totals['all_rows']+=1;totals['cuts']+=ys.count(-1)
            if exact_only:
                if not b:continue
            elif mid not in take and -1 not in ys:continue
            mm[j]=mm.get(j,0)|(1<<ix)
            expected[j,ix]=([j,ix,pathcode,length,fee,price],ys,a,b)
        for j,mid in lookup.items():
            mask,n=ids.pop(mid)
            assert sorted(row[1] for row in record['Y'] if row[0]==j)==[q for q in range(len(ms[mid]['f'])) if mask>>q&1]
        if not mm:continue
        _,salt,chosen=vs[idx]
        phases=max(mm)+1
        v=[w for j,k in enumerate(chosen[:phases]) for w in (k,number(spec['seed'],lookup.get(j,-1)),mm.get(j,0),spec['requests'][0][-1])]
        assert all(n==spec['requests'][0][-1] for _,_,n in spec['requests'][:3])
        keep.append((idx,[salt,phases,*spec['cfg'],spec['pair'],int(exact_only),*v],expected))
    assert not ids
    assert totals['cuts']==costs(label).get('cuts',0)
    def group(k):
        counts=Counter();proof=[]
        with service('reader') as h:
            for idx,v,expected in keep[k::5]:
                d=send(h,'reprice',src[idx],*v)
                calls,skip=d['A'][0]
                counts['choices']+=calls
                counts['late_cuts']+=skip
                for line in d['Q']:
                    key=tuple(line[:2])
                    head,y,a,b=expected.pop(key)
                    assert head==line[:6]
                    if exact_only:
                        it=iter(line[6:])
                        value=exact(it)
                        assert next(it,None) is None and value==Fraction(a,b),(label,idx,key,value,(a,b))
                        counts['rational']+=1
                    else:
                        assert y==line[6:],(label,idx,key,y,line)
                        counts['replayed']+=len(y)
                        counts['cuts_reproduced']+=y.count(-1)
                    counts['rows']+=1
                assert not expected
                proof.append([idx,sha(raw(d['Q']))])
        return counts,proof
    hashes=[]
    with ThreadPoolExecutor(5) as pool:
        for counts,proof in pool.map(group,range(5)):
            totals.update(counts);hashes+=proof
    assert totals['cuts_reproduced']==totals['cuts']
    obj=dict(reader=pin(executable('reader')),spec=pin(OUT/f'labels/{label}/spec.gz'),summary=totals,
             hashes=hashes,files={f.name:digest(f) for f in sorted((OUT/'labels'/label).iterdir())})
    save('review/'+label+'.gz',obj)
    print(label,totals,flush=True)
if __name__=='__main__':
    for group in sys.argv[1:]:
        if group=='pilot':
            for op in trials:part('pilot'+op,16)
        elif group=='ref':
            for op in ['ref1','ref2','x0','x1']:part(op,32)
        elif group=='aux':
            for op in ['audit','prices','pilot4','pilot8','pilot16','pilot32','pilot64']:part(op,12)
        else:
            for label in labels(group):part(label,64 if group!='Only' else 48)
