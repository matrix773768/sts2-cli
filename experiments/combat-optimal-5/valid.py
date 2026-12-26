"""Multiple candidates, never loaded in the formal runner."""
from registry import *
ARMS=['P','W','F4','A5','J5','F5','G6']
def part(n,j):
    d=J/'dev/d2'
    lab,pl,t=started('validation','v02',j)
    wall=time.perf_counter_ns()
    for ix,r in enumerate(specrows('validation')):
        if ix%n!=j:continue
        i,a,s=r['i'],r['a'],r['master'];k=seed(s,i,a)
        # All workers warm every path outside timing, on the same development root.
        if ix==j:
            z=triple(lab,pl,seedwarm(),0,1,'PWX',config(4))
            store(d/f'warm/{j}.gz',[t,z])
        for ii in range(len(ARMS)):
            arm=ARMS[(ii+ix//len(ARMS)+ix)%len(ARMS)]
            path=d/arm/f'{k}.gz'
            if path.exists():continue
            x=arm5(lab,pl,k,i,a,arm if arm in ('P','W')else 'X',{}if arm in ('P','W')else recipe(arm,i,a))
            assert x['root']==rid(next(g for g in roots(i)if g[1:3]==(r['hp0'],r['hp1'])))
            if arm not in ('P','W'):x['parts']=x['record'].pop('parts')
            x['peakAll']=x['peak'];x['peak']=x['peakAll'][2]
            store(path,x)
        if ix//n%40==0:print(j,ix,now(),maxima(lab,pl),flush=True)
    lab.close();pl.close()
    store(d/f'end/{j}.json',dict(wall=time.perf_counter_ns()-wall,free=safe(),at=now()))
def seedwarm():return next(masters('development'))
if __name__=='__main__':
    n=int(sys.argv[1])
    if len(sys.argv)==2:
        safe(9e9);assert n<=10
        t=time.perf_counter_ns()
        ps=[subprocess.Popen([sys.executable,'-B',__file__,str(n),str(j)])for j in range(n)]
        codes=[p.wait()for p in ps]
        print(codes,now(),(time.perf_counter_ns()-t)/1e9,flush=True)
        assert not any(codes)
    else:part(n,int(sys.argv[2]))
