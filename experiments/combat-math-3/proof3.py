from roots3 import *
def certify(s,tag='main'):
    r=read(Z3/f'{tag}/{s}.gz')
    g,h,b,e,d=st=state(r['root']);t=16
    file=f'proof/{tag}-{s}.gz'
    if (Z3/file).exists():return
    assert g[0]==7 and dp.deck(4)==(5,4,1,1,0,0,0,1,0,0) and dp.width(4,t)==8
    assert hashfile(dp.K/'build/k8/dp.exe')==read(dp.K/'build/k8/meta.json')['binary']
    u=dp.DP('k8')
    try:lo,hi,m,path,paid,stats,options,bits=u.call(3,4,t,g,b,h,e,d,True)
    finally:u.close()
    ref=set(rules4.segments(4,g,h,e))
    assert set(options)==ref,(ref-set(options),set(options)-ref)
    assert all(v[0]==boundary(st,w)[0]for w,v in options.items())
    z=dict(root=r['public'],t=t,mode=3,lo=lo,hi=hi,mass=m,path=path,paid=paid,stats=stats,bits=bits,
        options={dp.show(k):v for k,v in options.items()})
    put3(file,z)
    print(tag,s,stats[-1]*1e-9,len(options),path,[round(float(F(v)),4)if v!='inf'else None for v in [lo,hi,*options[tuple(r['a'])][1:],*options[tuple(r['b'])][1:]]])
if __name__=='__main__':
    for arg in sys.argv[1:]:certify(abs(int(arg)),'main'if int(arg)>0 else 'secondary')
