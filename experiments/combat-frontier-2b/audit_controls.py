"""Review the mechanism claims from raw conditional prices, visits, streams and timers."""
from audit_study import *
def check_panel():
    sel=read(A/'seapunk/plan.json')['new']
    modes=['raw','first','hand','D21']
    observed=np.zeros(4);n=0
    correct=collections.Counter()
    worst=[];eventcounts=collections.Counter()
    for a in sel:
        safe(False)
        p=W/f'centre/{a}-D21.npy';src=W/f'pipeline/D21-{a}.gz'
        assert digest(p)==read(p.with_suffix('.ok'))['sha']
        assert digest(src)==read(p.with_suffix('.ok'))['reference']
        ctl=np.load(p,mmap_mode='r',allow_pickle=False)
        values={};counts=collections.Counter();routes={}
        with gzip.open(W/f'op4/Q-{a:02}.gz')as f:
            h=orjson.loads(next(f))
            for s,m,k,t,at,j,w,c,dead,opts,proposal in h['events']:
                if m=='T':
                    assert counts[j]==0 or routes[j]==(w,opts)
                    counts[j]+=1;routes[j]=(w,opts)
            for ln in f:
                row=orjson.loads(ln)
                if row[0]=='retry':continue
                j=row[0];low=F(row[4])
                values[j]={w:float(F(v)-low)for w,c,v,_ in row[-1]}
        offset=0
        for j,seed,(_,_,lst,_)in get_gz(src):
            idx=[v[0]for v in lst];chosen,options=routes[j]
            assert idx==options
            mult=counts.pop(j);k=idx.index(chosen)
            size=len(idx)
            raw=np.asarray([v[4]for v in lst],float)
            assert raw.shape==(size,66)
            diff=raw-raw[k:k+1]
            correction=ctl[offset:offset+size]
            offset+=size
            # Centre the signed differences independently, including all zero comparisons.
            entries=diff[:,:,None]-np.concatenate((np.zeros((size,66,1)),correction-correction[k:k+1]),axis=2)
            samples=(entries-entries.mean(axis=1,keepdims=True))**2
            observed+=mult*samples.sum(axis=(0,1))/65
            n+=mult*(size-1)
        assert not counts and len(ctl)==offset
        g=W/f'gate/visits-{a}.gz'
        assert digest(g)==read(g.with_suffix('.ok'))['sha']
        for r in get_gz(g):
            size=len(r['seeds']);j=r['j'];price=values[j]
            for m,val in zip('APNFC',r['score'],strict=True):assert_close(price[r[m]],val)
            a0,p0,n0,f0,c0=r['score']
            assert abs(sum([r['bound'][0],*np.diff(r['bound']),n0-r['bound'][-1]])-n0)<1e-9
            eventcounts.update(dict(unique=1,visits=size,trigger=size*r['trigger'],changed=size*(r['P']!=r['N'])))
            correct.update(dict(net=size*(a0-n0),correct=size*max(0,a0-n0),harm=size*max(0,n0-a0),
                  deep=size*(p0-n0),released=size*(n0-f0)))
            if r['key']=='margin':worst.append((n0-f0,a,r['seeds'][0]))
        print(a,n,eventcounts['visits'],flush=True)
    variance=dict(zip(modes,(observed/n).tolist()))
    for m,x in variance.items():
        src=field('PAIR-NOISE',group='all',kind='all',mode=m)
        assert int(src['n'])==n
        assert_close(x,src['variance'])
    ref=field('GATE-READ',group='all')
    for k,v in eventcounts.items():assert_close(v,ref[k])
    for k,v in correct.items():assert_close(v/7560,ref[k])
    return dict(n=n,variance=variance,counts=eventcounts,largest_miss=max(worst))
def times():
    sel=read(A/'seapunk/plan.json')['new']
    vals={}
    for sub,doc in [('cash/speed','MORE-TIME'),('staged/bench','STAGED-TIME')]:
        groups=collections.defaultdict(list)
        for p in sorted((W/sub).glob('*.csv')):
            with p.open()as f:
                for t in csv.reader(f):
                    assert t[0]=='PERF'and int(t[5])<=int(t[6])<=int(t[7])
                    groups[t[1]].append((int(t[7]),int(t[8])))
        for m,r in groups.items():
            h=field(doc,m=m,**{'group'if doc=='MORE-TIME'else 'grid':'all'})
            assert len(r)==int(h['n'])
            for i,name in enumerate(('ms','cpu')):assert_close(mean(v[i]for v in r)/1e6,h[name])
            vals[m]=len(r)
    money=collections.defaultdict(dict)
    for file in sorted((W/'cash/raw').glob('*.csv')):
        a=int(file.stem.split('-')[1])
        with file.open()as f:
            for r in csv.reader(f):
                assert r[0]=='CASH'
                key=(a,r[2]+'.'+r[3])
                assert key not in money[r[1]]
                hist=list(map(float,r[8:]))
                assert len(hist)==65 and min(hist)>=0
                assert_close(sum(hist),1.)
                net=sum((70-i)*v for i,v in enumerate(hist[:-1]))
                charge=sum(i*v for i,v in enumerate(hist))
                money[r[1]][key]=float(r[5]),net,charge,hist[-1]
    for item in rows(DOC/'TALLY-ROOT.csv'):
        key=int(item['a']),item['hp']
        raw=money[item['m']][key]
        for value,k in zip(raw,['J','settled','loss','death'],strict=True):assert_close(value,item[k])
        assert_close(70-6*float(item['death'])-float(item['loss']),item['settled'])
    assert all(len(v)==len(sel)*12 for v in money.values())
    return dict(timers=vals,starts={k:len(v)for k,v in money.items()})
if __name__=='__main__':
    values=times()
    values.update(check_panel())
    path=W/'review'/'mechanisms.json'
    if path.exists():assert read(path)==json.loads(json.dumps(values))
    else:dump(path,values)
    print(values,flush=True)
