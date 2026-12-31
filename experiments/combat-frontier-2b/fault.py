from scope import *
def reproduce():
    os.environ['POR_FAULTS']=str(OUT/'faults')
    start()
    g=data('recheck/deep.gz')['cases'][16]
    case=data('fail/deep/'+g['name']+'-1.gz')
    with closing(port.Host('reval',math=False))as h,closing(port.Paired())as probe:
        h.paired=probe
        try:port.run(h,port.base(g['r'],h.probe),g['r'],case['request'],False)
        except RuntimeError as exc:
            assert str(exc)==case['msg']
            return
        raise AssertionError()
def show():
    p=max((OUT/'hosts').glob('*/faults/c-*-3626009947-*.json'),key=lambda p:p.stat().st_mtime)
    f=read(p);u=f['wanted'];v=f['reached']
    print(f['step'],f['tape'],[k for k in u.keys()|v.keys()if u.get(k)!=v.get(k)])
    for k in u:
        if u[k]==v[k]:continue
        if isinstance(u[k],list)and u[k]and isinstance(u[k][0],dict):
            def names(t):return [x.get('kind')for x in t[k]]
            print(k,names(u),names(v),sorted(map(str,u[k]))==sorted(map(str,v[k])))
        else:print(k,str(u[k])[:128],str(v[k])[:128])
if __name__=='__main__':
    if 'run'in sys.argv:reproduce()
    show()
