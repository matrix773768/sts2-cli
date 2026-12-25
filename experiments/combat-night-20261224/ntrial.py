from nengine import *
def run(tag,build,n='8',*arms):
    folder=T/'trial'/tag
    prepare(folder,build,'Full parity + first root cut, fixed development')
    boot(folder)
    rows=[]
    for step,row in enumerate(first(int(n))):
        i=int(row['i']);b=deep(i)
        assert row['enc']==b['enc']
        for arm in (arms or ['P','Width']):
            checktime(500);c=P if arm=='P' else WIDTH
            old=from_deep('fight',i,arm)
            c=dict(c,nticks=True) if build!='d1' else c
            a=battle(b,c)
            name=f'{step}-{arm}'
            h=save(folder,name,a)
            prev=identity(old);id=identity(a);bad=[k for k in id if prev[k]!=id[k]]
            print(step,arm,b['enc'],a['status'],a['policy_ns'],bad,flush=True)
            assert not bad,(i,arm,bad)
            rec=dict(i=i,arm=arm,h=h,expected=prev,current=id)
            if build!='d1':
                x=cut(b,c);rec['cut']=save(folder,name+'-cut',x)
                assert scrub(head(x))==scrub(head(a))
                y=cut(b,dict(c,night=1,ndetail=True));rec['shadow']=save(folder,name+'-shadow',y)
                assert scrub(head(y))==scrub(head(a))
            rows.append(rec)
    put(folder/'done.json',dict(rows=rows,at=now()))
