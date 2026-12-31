"""Cross the frozen native price recursions into exact public states. No answer enters the child process."""
from link_menu import *
import numpy as np
from complete import validate
from fresh import pack,unpack
TD=W/'transport2'
SIZES=[12,36,90,180,360]
COLS='plan refresh split blur pool flat static pooled shared merged new cover samples'.split()
def actor_code():
    src=once(source(),'fn main(){','fn earlier(){').replace('Prices','SimplePrices')
    parts=(X/'pipeline.rs').read_text('utf8')
    src+='\n'+parts[parts.index('fn opening('):parts.index('impl Continuation')]
    sector=(P/'sector.rs').read_text('utf8')
    src+="""
struct Board{enemies:Vec<Enemy>,turn:u32}
struct Enemy{hp:i32,max_hp:i32,kind:String}
type Value=();
macro_rules! json{($($s:tt)*)=>{()}}
"""
    src+=sector[sector.index('#[derive(Clone)]'):sector.index('impl Projection')]
    src+=sector[sector.index('const SIDE_G'):sector.index('    fn marginal(')]+'}\n'
    pool=(P/'native_supply.rs').read_text('utf8')
    src+=pool[pool.index('#[derive'):pool.index('pub(crate) fn supply')]
    src+=pool[pool.index('#[derive(Default)]'):pool.index('thread_local!')]
    routine=(P/'native.rs').read_text('utf8')
    src+=routine[routine.index('fn price_fr('):routine.index('fn trials_fr(')]
    return src+(X/'transport.rs').read_text('utf8')
def compile_trans():
    safe();TD.mkdir(exist_ok=True)
    raw=actor_code().encode();f=TD/'transport.rs'
    if not f.exists():f.write_bytes(raw)
    assert f.read_bytes()==raw
    env=dict(vars(instrument),ready=safe,W=A,TD=TD)
    exec(once(inspect.getsource(instrument.build),'exe=W/','exe=TD/'),env)
    if not(TD/'bring.exe').exists():env['build']('bring',f)
def seal_trans():
    add=[P/'native.rs',P/'sector.rs',P/'native_supply.rs',TD/'transport.rs',TD/'bring.exe',DOC/'TRANSPORT.md',DOC/'LOCK-PIPELINE.json']
    stamp('LOCK-TRANSPORT',dict(arms=COLS,cells=CELLS,tiers=SIZES,rule='TRANSPORT.md',seeds=validate()['seeds']),add)
def do_one(a,n):
    lock=read(DOC/'LOCK-TRANSPORT.json')
    exe=TD/'bring.exe'
    for p in (exe,TD/'transport.rs',X/'transport.rs'):
        assert digest(p)==lock['hashes'][p.relative_to(R.parent).as_posix()]
    target=TD/f'{a}-{n}.gz'
    if target.with_suffix('.ok').exists():
        assert digest(target)==read(target.with_suffix('.ok'))['sha'];return
    safe();t=time.perf_counter()
    states,idx=cases(a);seeds=set(validate()['seeds'][:n]);seen=set()
    for k in SIZES:
        if k>=n:break
        raw=TD/f'{a}-{k}.gz'
        if not raw.exists():continue
        assert digest(raw)==read(raw.with_suffix('.ok'))['sha']
        seen.update(v[0]for v in unpack(raw))
    rows0=[];high=0;total=0
    with subprocess.Popen([exe,str(a)],stdin=-1,stdout=-1)as p:
        try:
            for j,(w,opts,_,members)in idx.items():
                if j in seen or not any(s in seeds for s,_ in members):continue
                if len(rows0)%50==0:
                    if now()>=HAND:return
                    safe(False)
                z,st,_,_,_,menu=states[j]
                words=[w]+[v for v in opts if v!=w]
                key=(1<<48)+(a<<32)+(j<<10)
                p.stdin.write((' '.join(map(str,(key,*vector(z,st),*words)))+'\n').encode());p.stdin.flush()
                vals=list(map(float,p.stdout.readline().split()))
                assert len(vals)==len(words)*len(COLS)and np.isfinite(vals).all()
                q=np.array(vals).reshape(-1,len(COLS))
                assert q.min()>=0 and q[:,-2].max()<1+1e-6 and q[:,-1].max()<=96
                rows0.append([j,words,q.tolist()])
                total+=len(words);high=max(high,peak(p));assert high<5.5e9
                if len(rows0)%200==1:print(a,n,len(rows0),total,round(time.perf_counter()-t,2),flush=True)
        finally:p.stdin.close()
        assert p.wait()==0
    pack(target,rows0,t);print('done',a,n,len(rows0),total,high,round(time.perf_counter()-t,2),flush=True)
if __name__=='__main__':
    if sys.argv[1]=='build':compile_trans()
    if sys.argv[1]=='lock':seal_trans()
    if sys.argv[1]=='run':
        n,lane,nt=map(int,sys.argv[2:]);assert n in SIZES
        for a in CELLS[lane::nt]:
            if now()<HAND:do_one(a,n)
