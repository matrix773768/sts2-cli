"""All shadow rows come from actual P/Width legal frontiers in an isolated development partition."""
from rootpanel import *
from fitlock import Z
import itertools
def samplepath(p,i):
    return p/'labels'/str(i//128)/f'{i}.gz'
def teacher(pair):
    jobs,x=pair;d=[]
    donor=ep.getdata(x)
    for r in jobs:
        assert x[2]==donor['seed'] and r['master']==canon(x[2])['master']
        b=poentry.encounter(donor,r['j'])
        assert ep.key(r['master'],b['idx'],x,b)==r['binding'] and b['enc']==r['enc']
        pos=rootat(b) if r['step']=='pick' else 0
        if pos is None:
            d.append(dict(step=None,ref=sig(r)));continue
        force=condition(b,pos);opts=dict(policy('N2816m12'),nticks=True,tx_force=force)
        a=cut(b,opts);z=head(a);m=compact(a)
        assert not z['stats']['invalid'] and z['stats']['steps']<=2816 and not a['world']['por']['counts'][0]
        menu=z['nplan']['labels']
        assert len(menu)+z['stats']['root_tried']==z['stats']['attempts']
        assert all(p>=1 and len(seq)>=2 and len(feat)==64 for p,seq,feat in menu)
        assert len(set(tuple(t[1])for t in menu))==len(menu)
        strict=r['rank']%151==0
        if strict:
            q=compact(cut(b,dict(WIDTH,nticks=True,tx_force=force)))
            assert essentials(m)==essentials(q) and m['stats']==q['stats']
        d.append(dict(ref=sig(r),step=pos,root=m['position'],enc=b['enc'],world=r['master'],i=b['idx'],evidence=sig(force),
                  cost=m['bill']['strategy'],sampled=strict,stamp=essentials(m),teacher=menu,
                  stats=m['stats'],choice=m['chosen'],targets=[v[:4]for v in m['outcomes']]))
    i=jobs[0]['rank'];h=put(samplepath(folder_fit,i),d)
    return [i,h,len(d),sum(len(q.get('teacher',[])) for q in d),sum(q.get('sampled',False)for q in d)]
def setup(path,slots):
    global folder_fit
    folder_fit=path
    init(path,slots,0)
def run(label,build,lo,hi,workers='12',reserve='11400',resume='0'):
    first_i,last_i,n,spare=map(int,(lo,hi,workers,reserve))
    assert 0<=first_i<last_i<=7168 and 0<n<=16 and label.isalnum()
    assert (first_i==0 and last_i==224)or(first_i>=224 and first_i%224==last_i%224==0)
    checktime(spare);guard(3e9)
    meta=read(Z/'fit-lock.json');assert meta['chosen']==fh(Z/'fit.gz')
    table=T/'pool/b2/map.gz'
    assert read(table.parent/'done.json')['donors']==fh(table)
    sources=read(table)
    q=[r for r in read(Z/'fit.gz')if first_i<=r['rank']<last_i]
    jobs=[(list(group),sources[k])for k,group in itertools.groupby(q,key=lambda x:x['master'])]
    assert len(jobs)==last_i-first_i and all(len(u)==2 for u,v in jobs)
    path=Z/label;total=len(jobs)
    desc=dict(build=build,exe=binary(build),roster=sig(q),cfg=policy('N2816m12'),policy='shadow-only',
              source=fh(Path(__file__)),begin=first_i,end=last_i,n=n,lock=fh(Z/'fit-lock.json'))
    if resume=='0':
        prepare(path,build,'shadow proposal data - no new starting worlds')
        put(path/'contract.json',desc)
    else:assert resume=='1'and desc==read(path/'contract.json') and not (path/'complete.gz').exists()
    refs={};todo=[];start=clock();cpu=accounting()
    for g,s in jobs:
        i=g[0]['rank'];a=samplepath(path,i)
        if a.exists():
            assert resume=='1';d=read(a);assert [z['ref']for z in d]==[sig(r)for r in g]
            refs[i]=[i,fh(a),len(d),sum(len(z.get('teacher',[]))for z in d),sum(z.get('sampled',False)for z in d)]
        else:todo.append((g,s))
    from concurrent.futures import wait,FIRST_COMPLETED
    if todo:
        with ProcessPoolExecutor(n,initializer=setup,initargs=(path,mp.Value('i',0)))as ex:
            assert all(f.result()for f in [ex.submit(warm,j)for j in range(n*2)])
            t=clock();step=0;run_cpu=accounting();last=0;futures=set()
            while step<len(todo)or futures:
                while step<len(todo)and len(futures)<3*n and time.time()+spare<END:
                    futures.add(ex.submit(teacher,todo[step]));step+=1
                if not futures:break
                done,futures=wait(futures,return_when=FIRST_COMPLETED)
                for f in done:
                    z=f.result();refs[z[0]]=z
                if clock()-last>40 or len(refs)==total:
                    last=clock();print(label,now(),len(refs),total,sum(r[3]for r in refs.values()),round(last-t,2),
                                      round(guard()['free']/1e9,3),flush=True)
            active=clock()-t;warmcpu=accounting()-run_cpu
        put(path/'runs'/f'{time.time_ns()}.json',dict(active=active,work=warmcpu,total=clock()-start,cpu=accounting()-cpu,
                   added=step,present=len(refs)))
    if len(refs)<total:
        print('stopped before reserve');return
    stats=dict(rows=sum(r[2]for r in refs.values()),examples=sum(r[3]for r in refs.values()),parity=sum(r[4]for r in refs.values()))
    put(path/'complete.gz',dict(at=now(),contract=fh(path/'contract.json'),ledger=[refs[i]for i in range(first_i,last_i)],stats=stats))
    print(label,now(),stats)
