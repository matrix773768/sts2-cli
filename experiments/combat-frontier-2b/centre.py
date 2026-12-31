"""Reuses all D21 simulation keys and promises. No combinatorial prices in the request."""
from link_menu import ARCS,cases,once,source,instrument,inspect
from swap import *
import link_menu
C=W/'centre'
COHORT=[a for a in sl.extra if a not in CELLS]
def setup():
    safe()
    assert len(COHORT)==13
    C.mkdir(exist_ok=True)
    src=C/'correction.rs'
    raw=once(link_menu.code(),'fn main(){pipeline()}','')+(X/'centre.rs').read_text('utf8')
    if not src.exists():src.write_bytes(raw.encode())
    assert src.read_bytes()==raw.encode()
    env=dict(vars(instrument),ready=safe,W=A,C=C)
    exec(once(inspect.getsource(instrument.build),'exe=W/','exe=C/'),env)
    if not (C/'correction.exe').exists():env['build']('correction',src)
def register(group):
    extra=[DOC/'LOCK-PIPELINE.json',DOC/'PIPELINE.md',DOC/'CENTRE.md',C/'correction.exe',C/'correction.rs',
        link_menu.BASE/'study.exe',DOC/'LINK-COST.csv',DOC/'LINK-ERROR.csv']
    cells=CELLS if group=='dev'else COHORT
    assert group in ('dev','extra')
    extra.extend(result(a).with_suffix('.ok')for a in cells)
    stamp('LOCK-CENTRE-'+group.upper(),dict(arms=ARCS if group=='dev'else ['D21'],cells=cells,primary='CENTRE.md',
        denominator=360,kind='fixed T menus with original empirical reach, mathematical action repricing'),extra)
def locations(a,m):return C/f'{a}-{m}.npy'
def load_q(a):
    p=link_menu.BASE/f'D21-{a}.gz'
    assert digest(p)==read(p.with_suffix('.ok'))['sha']
    with gzip.open(p)as f:return orjson.loads(f.read())
def run(a,m,n=0):
    safe()
    q=locations(a,m)
    if q.with_suffix('.ok').exists():
        assert digest(q)==read(q.with_suffix('.ok'))['sha'];return
    if not n:
        key='DEV'if a in CELLS else 'EXTRA'
        lock=read(DOC/('LOCK-CENTRE-'+key+'.json'))
        assert a in lock['plan']['cells']and m in lock['plan']['arms']
        for z in (C/'correction.exe',result(a).with_suffix('.ok')):
            assert digest(z)==lock['hashes'][z.relative_to(R.parent).as_posix()]
    raw=load_q(a);states,idx=cases(a)
    if n:raw=raw[:n]
    st=time.perf_counter()
    low=0;high=0;data=[]
    while low<len(raw):
        with subprocess.Popen([C/'correction.exe',str(a),m],stdin=-1,stdout=-1)as p:
            try:
                for num in range(low,len(raw)):
                    if num%30==0:
                        safe(False)
                        if now()>=HAND:return
                    j,seed,x=raw[num];z,s=states[j][:2]
                    words=idx[j][1]
                    assert words==[r[0]for r in x[2]]
                    t=(seed,*vector(z,s),*words)
                    p.stdin.write((' '.join(map(str,t))+'\n').encode());p.stdin.flush()
                    buf=p.stdout.read(8+len(words)*66*32)
                    v=np.frombuffer(buf,dtype='<f8')
                    assert v[0]==x[0]and np.isfinite(v).all()
                    u=v[1:].reshape(-1,66,4)
                    assert np.array_equal(u[:,:,0],np.array([q[4]for q in x[2]]))
                    data.append(u)
                    high=max(high,peak(p));assert high<5.5e9
                    low=num+1
                    if num%500==0:print(a,m,num,len(raw),round(high/1.e9,2),round(time.perf_counter()-st,2),flush=True)
                    if high>3.9e9 and peak(p)>3.9e9:break
            finally:p.stdin.close()
            assert p.wait()==0
    elapsed=time.perf_counter()-st
    if not n:
        with q.open('xb')as f:np.save(f,np.vstack(data)[:,:,1:].copy())
        dump(q.with_suffix('.ok'),dict(sha=digest(q),reference=digest(link_menu.BASE/f'D21-{a}.gz'),m=m,a=a,
            n=low,peak=high,wall=elapsed,count=sum(len(v)for v in data)))
    print(a,m,len(data),high,round(elapsed,2),flush=True)
def batch(group):
    lock=read(DOC/('LOCK-CENTRE-'+group.upper()+'.json'))
    for m in lock['plan']['arms']:
        for a in lock['plan']['cells']:
            while ram()<8e9:safe(False);time.sleep(60)
            if now()>=HAND:return
            if group=='extra'and not (link_menu.BASE/f'D21-{a}.ok').exists():
                # The extra cells are independently preregistered here, outside the earlier 8.
                assert lock['hashes'][(link_menu.BASE/'study.exe').relative_to(R.parent).as_posix()]==digest(link_menu.BASE/'study.exe')
                def validate_extra(path):
                    return lock if path==DOC/'LOCK-PIPELINE.json'else read(path)
                from types import FunctionType
                FunctionType(link_menu.run.__code__,dict(vars(link_menu),read=validate_extra))(a,'D21',0)
            run(a,m)
if __name__=='__main__':
    if sys.argv[1]=='prepare':setup()
    elif sys.argv[1]=='lock':register(sys.argv[2])
    elif sys.argv[1]=='batch':batch(sys.argv[2])
    else:run(int(sys.argv[1]),sys.argv[2],int(sys.argv[3]))
