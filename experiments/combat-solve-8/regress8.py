"""Restore old native tapes, including both previously excluded listeners."""
from scope8 import *
def regression(tag,label):
    preflight();bind8()
    p=Probe('g3')
    res=[];fail=[];rejected=[]
    try:
        for v in read(L/'combat-solve-6/run01/counter.gz'):
            frames=p(**v['inp'],actions=v['tape'])
            assert frames==v['frames']
            diff=[]
            for j,expected,h in v['outcomes']:
                nf=p(**v['inp'],actions=v['tape']+[j])[-1]
                assert h==sha(raw(nf))and expected==[c['kind']for c in nf['board']['top']]
                diff.append(tuple(expected))
            assert len(set(diff))>1
            rejected.append(dict(hash=sha(raw(frames)),delta=diff,tape=v['tape']))
        risk=read(Z7/'risk/r2.gz')
        assert not risk['errors']
        for z in read(Z7/'counter.gz')+risk['ok']:
            frames=p(**z['inp'],actions=z['tape'])
            assert frames==z['frames'],z['name']
            j=-1
            with worker8(tag)as u:
                try:
                    g=Game8(frames[0]);g.maxhp=frames[0]['board']['max_hp'];s=g.init
                    ids=[]
                    for j,(f,i,nf)in enumerate(zip(frames[:-1],z['tape'],frames[1:],strict=True)):
                        menu=compare8(g,s,u,f);a=next(a for a in menu if menu[a]==i)
                        y,c,w,d=edge8(g,s,a,u,f['board']['hp'],nf)
                        if y:compare8(g,y,u,nf)
                        ids.append([a,w,d,c]);s=y
                    if 'ids'in z:
                        for (a,w,d,c),(A,W,D,C) in zip(ids,z['ids'],strict=True):
                            assert (a,c,w*D)==(A,C,W*d),(a,c,w,d,A,C,W,D)
                    res.append(dict(name=z['name'],ids=ids,old_error='error'in z,hash=sha(raw(frames))))
                except Exception:
                    err=traceback.format_exc()[-3000:]
                    print(z['name'],j,err[-230:]);fail.append(dict(name=z['name'],j=j,err=err))
    finally:p.close()
    save('regress/'+label+'.gz',dict(tag=tag,ok=res,failed=fail,negative=rejected))
    print(len(res),'pass',len(fail),'fail',len(rejected),'known ambiguous',[r['name']for r in res if r['old_error']])
    assert len(res)==32
if __name__=='__main__':regression(*sys.argv[1:])
