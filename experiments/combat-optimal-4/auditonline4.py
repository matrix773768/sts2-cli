from online4 import *
from quote4 import execute
from duet4 import Both
def verified(s,i,a):return K/f'live-audit/{cell(i,a)}-{s}.gz'
def posterior(s,i,a,lab):
    folder=verified(s,i,a)
    if folder.exists():return
    n=seed(s,i,a);f=lab.start(n)
    g,h,b=see(a,f,[origin(i,a,f)],deck(a));done={};curves={};groups0=defaultdict(list)
    for *_,level in [v for v in schedule()if v[:3]==(s,i,a)]:
        r=read(name(s,i,a,level));assert n==r['n']
        y=lab(seed=n,init=True,actions=r['tape'])
        assert r['digest']==sha(raw(y))
        if level in ('P','W'):continue
        assert r['init']==sha(raw(f))and raw(r['root'])==raw([g,h,b,3,0])
        assert not any(hit(level,z)for z in r['curve'][:-1])
        low,high=0,math.inf
        for l in r['curve']:
            tt=l['t'];v=interval([l['L'],l['U']])
            assert low<=v[0]<=v[1]<=high
            low,high=v
            assert raw(l['moves'])==raw(curves.setdefault(tt,l['moves']))
            assert set(l['moves'])==set(legal(a,g,h,3))
            assert str(high-low)==l['epsV']
            if l['U']!='inf':
                assert interval(l['moves'][l['action']])[1]==high
                assert str(max(0,high-min((F(p[0])for k,p in l['moves'].items()if k!=l['action']),default=high)))==l['epsA']
        last=r['curve'][-1];t=last['t']
        assert hit(level,last)==(not r['fallback'])
        if r['fallback']:
            assert r['tape']==read(name(s,i,a,'P'))['tape']
        groups0[t].append(r)
    for t,records in sorted(groups0.items()):
        last=records[0]['curve'][-1]
        z=Both(a,t);st=tick(z.p)
        v,opts,stats=z.go(g,b,h)
        y=elapsed(st,z.p);z.close()
        assert v==[last['L'],last['U']]and opts==curves[t]
        r=dict(v=v,actions=opts,verify=y,stats=stats,levels=[item['level']for item in records])
        done[t]=r
        if last['U']=='inf':continue
        z=DP('k'+str(width(a,t)));st=tick(z.p)
        def pick(k,u,bag,hh,e,d):
            root=k==t and e==3
            _,hi,_,p,c,*_=z.call(int(root),a,k,u,bag,hh,e,d,root)
            assert hi!='inf'
            return p,c,hi
        frames,tape,parts=execute(lab,i,a,n,pick,t)
        r.update(cold=elapsed(st,z.p),digest=sha(raw(frames)),parts=parts)
        z.close()
        for row in records:
            assert row['digest']==r['digest']and row['tape']==tape
            assert raw(parts)==raw([(x['p'],x['pay'],x['upper'])for x in row['parts']])
    put(folder,dict(stops=done,levels=len(curves),at=now()))
    print(s,i,a,len(done),now(),flush=True)
if __name__=='__main__':
    lab=Lab()
    for s,i,a,lv in schedule():
        if lv!='state':continue
        while avail()<1.5e9:time.sleep(12)
        posterior(s,i,a,lab)
    lab.close()
