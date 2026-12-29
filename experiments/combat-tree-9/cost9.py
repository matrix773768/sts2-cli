"""Instrument the frozen binary's Rust sources in a separate directory.
Do not change the underlying rlibs, the controller, the sample or its timings.
Count shared end-of-turn phases conservatively. Inspect every search edge.
"""
from review9 import *
from preflight9 import clean
from meter9 import prepare
STAMP=r'''
#[link(name="kernel32")]
extern "system" {
 fn GetCurrentThread()->isize;
 fn GetThreadTimes(h:isize,ct:*mut u64,et:*mut u64,kt:*mut u64,ut:*mut u64)->i32;
 fn QueryThreadCycleTime(h:isize,count:*mut u64)->i32;
}
fn stamps()->[u64;2]{
 unsafe{
 let h=GetCurrentThread();
 let(mut ct,mut et,mut kt,mut ut,mut cycles)=(0,0,0,0,0);
 assert_ne!(GetThreadTimes(h,&mut ct,&mut et,&mut kt,&mut ut),0);
 assert_ne!(QueryThreadCycleTime(h,&mut cycles),0);
 [100*(kt+ut),cycles]
 }
}
'''
BILL=r'''
 if w.lim!=0{
  let after=stamps();
  let step=matches!(b.run,Action::EndTurn);
  let generic=step||borrowed;
  let base=if generic{4}else{0};
  w.account[base]+=1;w.account[base+1]+=after[0]-before[0];
  w.account[base+2]+=after[1]-before[1];w.account[base+3]+=ns;
  w.account[8]+=step as u64;
  w.account[9]+=(borrowed&&step)as u64;
  w.account[10]+=(generic&&stop.is_none())as u64;
  w.account[11]+=(!generic&&(p.borrowed||p.phase9))as u64;
  w.account[12]+=(step&&stop.is_none())as u64;
  w.account[13]+=(step&&borrowed&&stop.is_none())as u64;
 }
'''
def transform(s):
    s=once(s,'pub math:u64','pub account:[u64;14],pub math:u64')
    s=once(s,'{"m":self.math','{"cost9":self.account,"m":self.math')
    s=once(s,'pub borrowed:bool','pub phase9:bool,pub borrowed:bool')
    s=once(s,'spent:0.,borrowed:false','spent:0.,borrowed:false,phase9:false')
    s=once(s,'+paid as f64,borrowed}','+paid as f64,borrowed,phase9:matches!(b.run,Action::EndTurn)}')
    s=once(s,'let tick=Instant::now();','if w.closed&&matches!(b.run,Action::EndTurn){return Err("disabled/shared_phase".into())}let before=stamps();let tick=Instant::now();')
    s=once(s,'if borrowed{',BILL+'if borrowed{')
    return s+STAMP
def compile_offline(tag):
    folder=prepare(tag)
    at=folder.parent/'cost'
    if (at/'bind.json').exists():
        meta=read(at/'bind.json');assert meta['program']==digest(at/'cost.exe') and meta['script']==digest(__file__)
        return at
    at.mkdir(parents=True,exist_ok=True)
    pins=get(f'build/{tag}/inputs.json')['src']
    code={}
    for k in ['tree9.rs','por9.rs','kernel9.rs','e58.rs','nn9.rs','online5.rs','definitions5.rs','facts5.rs','nativefacts.rs','memory5.inc']:
        path='src/bin/'+k;p=SRC/path;assert digest(p)==pins[path]
        data=p.read_bytes()
        if k=='kernel9.rs':data=transform(data.decode('utf-8')).encode()
        code[k]=exclusive(at/k,data)
    args=read(folder/'bind.json')['cmd']
    args[args.index('meter.exe')]='cost.exe';args[-1]='tree9.rs'
    env=dict(os.environ,PATH=str(Path(args[0]).parent)+os.pathsep+os.environ['PATH'])
    r=subprocess.run(args,cwd=at,env=env,capture_output=True)
    if r.returncode:
        write(at/f'error-{time.time_ns()}.log',r.stderr)
        print(r.stderr.decode(errors='replace')[:1200]);r.check_returncode()
    write(at/'bind.json',dict(program=digest(at/'cost.exe'),script=digest(__file__),code=code,cmd=args))
    return at
class Examiner(Tree):
    def __init__(self,tag):
        self.tag=tag;folder=compile_offline(tag)
        self.exe=folder/'cost.exe';self.log=folder/f'run-{time.time_ns()}.log'
        with self.log.open('xb')as log:
            self.p=subprocess.Popen([self.exe],stdin=-1,stdout=-1,stderr=log,env=dict(os.environ,TREE9_MODEL=str(network()),RUST_BACKTRACE='1'))
def request(it,bun):
    if it['source']=='eb':return hdr(restore1.trusted_entry(bun,it['slot'])['prefix'])
    return hdr(proof.slim(get("p2/{source}/{i:04}.gz".format(**it))['world'],it['j']))
def check_again(x,y,cost):
    assert 'gap'not in y,y.get('gap')
    assert all(y[k]==x[k] for k in ('hp','won','paid','drinks','discards','entry','tape'))
    sums=Counter()
    for l,r in zip(x['rows'],y['rows'],strict=True):
        assert all(l[k]==r[k] for k in ('k','t','card','a','op','queue','reveal','menu','hp','paid'))
        assert bool(l['s'])==bool(r['s'])
        if not l['s']:continue
        q=clean(r['s']);q['trace']=None;w=q['work']
        if cost:
            ctr=w.pop('cost9')
            v=dict(zip('m math_cpu math_cycles math_wall g general_cpu general_cycles general_wall phases overlap rejoined returns phase_done both_done'.split(),ctr,strict=True))
            assert v['g']==w['g']+v['phases']-v['overlap']
            assert v['rejoined']==w['rejoin']+v['phase_done']-v['both_done']
            assert 0<=v['returns']<=v['m'] and v['m']+v['g']==w['m']+w['g']
            sums.update(v)
        assert w['checks']==w['m']+w['g']
        sums['verified']+=w['checks']
        w['checks']=0
        assert q==clean(l['s'])
    return sums
def observed(tag,s):return OUT/f'review/{tag}/counts/{s}.gz'
def run(tag,n=None):
    guard(True);f=locked(tag);items=base(tag);bun=bundle()
    start=time.time();summ=Counter();types=Counter()
    code=digest(__file__)
    with closing(Examiner(tag))as host:
        for j,it in enumerate(items[:n],1):
            s=it['slot'];p=observed(tag,s)
            u=read(review_path(tag,s))['arms']['E']
            if u['status']!='FULL':
                types['X']+=1;continue
            if not p.exists():
                req=request(it,bun)
                assert sha(raw([req['seed'],req['prefix']]))==it['entry_sha256']
                x=get(f'{tag}/fixed/E/{s}.gz')['result']
                try:
                    y=host.ask(**req,**f['arms']['E'],inspect=True,audit_salt=452791+it['n']*1009)
                    counters=check_again(x,y,True)
                except Exception:
                    save(f'incidents/differential-{time.time_ns()}.json',dict(slot=s,err=traceback.format_exc(),log=host.log.name))
                    raise
                assert counters['verified']==u['work']['m']+u['work']['g']
                save(p.relative_to(OUT),orjson.dumps(dict(slot=s,code=code,receipt=u['receipt'],counts=counters)))
            rerun=read(p)
            assert rerun['receipt']==u['receipt']and rerun['slot']==s and rerun['code']==code
            v=rerun['counts'];summ.update(v)
            types['H'if v['g']else'M']+=1
            if j%128==0:info('compared',j,types,summ['verified'],round(time.time()-start,1))
    if n is None:exclusive(OUT/f'review/{tag}/counts.json',dict(counts=summ,types=types,script=code))
    info('inspected',types,summ)
if __name__=='__main__':run(sys.argv[1],*map(int,sys.argv[2:]))
