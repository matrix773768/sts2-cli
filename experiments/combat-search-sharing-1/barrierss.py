"""Small support tactical test. Generation is independent of the label score."""
from buildss import research,once,build,source
from gridss import *
def local():
    v=research(source())
    x=once(v['math12.rs'],'let rows=group.into_iter().map(|(l,h,p,r,y)|{','''if !full || group.len()<2{continue}
        let rows=group.into_iter().map(|(l,h,p,r,y)|{''')
    x=once(x,'let mut ans=self.cell_ss(y.clone(),w.inspect,fuel);',
        'let ans=crate::wide12::local_ss(y.clone(),w.inspect,small as usize);')
    x=once(x,'''if small>0 && !y.s.is_over{
                ans["proof"]=crate::wide12::cert_ss(y,w.inspect,small as usize);
            }''','')
    v['math12.rs']=x
    v['wide12.rs']+='\n'+(HOME/'barrier.rs').read_text('utf8')
    return v

def collect_local(tag,series,label,depth,inspect,limit,lane,total):
    check()
    files=sorted((OUT/'grid'/series).glob('*.gz'))
    n=0;c=Counter()
    assert files
    with conf(6415,SS1_GRID=32,SS1_SMALL=int(depth)),closing(Client(tag))as host:
        for k,f in enumerate(files):
            if k%int(total)!=int(lane):continue
            x=read(f);r=x['r']
            useful=[a for a in x['data']['arms']if a['full']and len(a['rows'])>1]
            if not useful:continue
            n+=1
            if int(limit)and n>int(limit):break
            path=f'barrier/{label}/{f.name}'
            if (OUT/path).exists():continue
            guard()
            a=host.wide(query(r),once=True,step_d=r['idx'],inspect=bool(int(inspect)))
            new=a['s']['arms']
            for b,h in zip(useful,new,strict=True):
                assert all(b[t]==h[t]for t in ('j','name','full','path'))
                for ori,test in zip(b['rows'],h['rows'],strict=True):
                    assert ori[:4]==test[:4]
                    ob=ori[4];t=test[4];assert ob['end']==t['terminal']
                    if t['terminal']:continue
                    assert ob['pub']==t['pub']
                    c.update(rows=1,edges=len(t['rows']),diff=t['work']['checks'])
                    if int(inspect):assert t['work']['checks']==len(t['rows'])
                c['laws']+=1
            if n<=3:
                twin=host.wide(query(r),once=True,step_d=r['idx'],audit_salt=137209)
                for b,h in zip(twin['s']['arms'],new,strict=True):
                    assert b['path']==h['path']
                    for ori,test in zip(b['rows'],h['rows'],strict=True):
                        assert ori[:4]==test[:4]
                        for field in ('pub','terminal','rows','win'):
                            assert ori[4].get(field)==test[4].get(field)
            save(path,orjson.dumps(dict(r=r,grid=series,hash=digest(f),tag=tag,limit=int(depth),arms=new)))
            if n in (1,5)or n%30==0:info(lane,n,c)
    info('done',lane,c)
if __name__=='__main__':
    name,*a=sys.argv[1:]
    if name=='make':build(a[0],local())
    elif name=='run':lanes(int(a[-1]),'local',*a[:-1])
    elif name=='local':collect_local(*a)
    else:raise ValueError(name)
