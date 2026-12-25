from auditonline4 import *
def extra_check(s,i,a):
    f=K/f'live-rest/{cell(i,a)}-{s}.gz'
    if f.exists():return
    x=read(name(s,i,a,'state'));v=read(verified(s,i,a))['stops']
    g,h,b,e,d=x['root'];missing={}
    for r in x['curve']:
        t=r['t']
        if str(t)in v:continue
        while avail()<1.8e9:time.sleep(15)
        z=Both(a,t);st=tick(z.p)
        y,opts,stats=z.go(g,b,h)
        res=elapsed(st,z.p);z.close()
        assert [r['L'],r['U']]==y and r['moves']==opts
        missing[t]=dict(v=y,actions=opts,verify=res,stats=stats)
    assert len(x['curve'])==len(missing)+len(v)
    put(f,missing);print(s,i,a,len(missing),now(),flush=True)
if __name__=='__main__':
    for s,i,a,v in schedule():
        if v=='state':extra_check(s,i,a)
