"""Resume unfinished value labels. Size the fresh memo's denominator by the longest request."""
from prices import *
import inspect
def restore():
    safe();p=result(4)
    if p.with_suffix('.ok').exists():return
    saved=ST/'partial4.bin'
    if not saved.exists():shutil.copyfile(p,saved)
    assert digest(saved)==digest(p)
    with gzip.open(saved)as f:
        header=orjson.loads(next(f))
        src=list(map(orjson.loads,f))
    assert header['a']==4 and header['count']==6235 and len(src)==6236
    assert header['inputs']==[digest(path('pass',z,4).with_suffix('.ok'))for z in range(6)]
    done={r[0]for r in src if r[0]!='retry'}
    retry=[r[1:]for r in src if r[0]=='retry']
    assert len(retry)==8 and len(done)==6228 and src[-1][0]==384
    assert src[-1][3]==17 and max(r[3]for r in retry)==16
    more=[];high=0;start=time.time()
    tag='k16';exe=location(tag)
    assert digest(exe)==read(OLD/'LOCK-CACHE.json')['sha256'][exe.relative_to(R.parent).as_posix()]
    with closing(Packed(tag))as s:
        for k,(j,z,st,t,*old)in enumerate(sorted(retry,key=lambda r:-r[3])):
            safe(False)
            g,h,b,e,d=st;l,u,v,w,c,_,allq,_=s.call(int(k==0),4,t+4,g,b,h,e,d,True)
            high=max(high,peak(s.p));assert high<5.5e9
            entry=[j,z,st,t+4,l,u,v,word4(w),[[word4(x),*q]for x,q in allq.items()]]
            if j in done:assert entry==src[-1]
            else:more.append(entry)
    assert len(more)==7 and all(r[4]==r[5]and all(x[2]==x[3]for x in r[8])for r in more)
    addition=b''.join(orjson.dumps(v)+b'\n'for v in more)
    with p.open('ab')as f:f.write(gzip.compress(addition,compresslevel=2))
    dump(p.with_suffix('.ok'),dict(a=4,sha=digest(p),gaps=0,peak=high,n=header['count'],events=len(header['events']),
        utc=now(),partial=digest(saved),wall=None,price=None,rerun=time.time()-start,
        attempt=[dict(initial=6235,more=8,before_failure=1,first=17,second=20),dict(version=tag,n=8,reproduced=1,added=7)]))
    print('completed retry menu',high,flush=True)
def finish():
    src=inspect.getsource(table)
    assert src.count('for ix in pending:')==1
    src=src.replace('for ix in pending:', 'for ix in sorted(pending,key=lambda j:states[j][0]):')
    ctx=dict(globals())
    exec(src,ctx)
    for a in (8,6,5,0,7):
        if not result(a).with_suffix('.ok').exists():ctx['table'](a,result(a))
if __name__=='__main__':restore();finish()
