"""Trace card arrivals in a private offline observer. No card identifiers leave the observer."""
from contract2 import *
from sources2 import Inputs
from extra2 import ORIG
from native2 import Pipe
import subprocess
from concurrent.futures import ProcessPoolExecutor
from multiprocessing.util import Finalize
import library2
BUILD=W/'hand-build'
EXE=BUILD/'hands.exe'
def patch(text):
    batch='let (moved, shuffles) = crate::cards::draw_signaling_for('
    order=text.index(batch)
    pos=text.index(');',order)+2
    text=text[:pos]+"""
        DATA2_DRAWS.with_borrow_mut(|output| if let Some(log)=output {
            log.extend(self.player.hand.iter().skip(hand_len_before).take(moved).map(|x|x.get()));
        });
        """+text[pos:]
    order=text.index('fn draw_suspending_collecting(')
    mark='self.player.hand.push(uid);'
    pos=text.index(mark,order)+len(mark)
    text=text[:pos]+"""
        DATA2_DRAWS.with_borrow_mut(|output| if let Some(log)=output {log.push(uid.get());});
        """+text[pos:]
    return text+"""
thread_local!{
    pub static DATA2_DRAWS: std::cell::RefCell<Option<Vec<u32>>> = std::cell::RefCell::new(None);
}
"""
def build():
    guard(1_400_000_000)
    started=elapsed()
    old=L/'combat-por-2/run01/build/guarded/simulation'
    base=read(ORIG/'input.json')
    assert digest(ORIG/'input.json')==read(ORIG/'pin.json')['input']==digest(H/'build/f8/input.json')
    src=BUILD/'src';rules=BUILD/'rules'
    def put_checked(path,b):
        if not path.exists():put(path,b)
        assert digest(path)==sha(b)
    before={};after={}
    for f in [old/'Cargo.toml',*(old/'crates').rglob('*')]:
        if not f.is_file():continue
        name=f.relative_to(old).as_posix()
        b=f.read_bytes();before[name]=sha(b)
        if name=='crates/sts2-core/src/lib.rs':b=patch(b.decode()).encode()
        after[name]=sha(b)
        put_checked(rules/name,b)
    assert len(before.items()-after.items())==1
    for key,h in base['inputs'].items():
        b=(ORIG/'src'/key).read_bytes()
        assert sha(b)==h
        if key=='src/bin/rep4a1.rs':b=(E/'hands2.rs').read_bytes()
        if key=='Cargo.toml':
            b=b.replace(old.as_posix().encode(),rules.as_posix().encode())
            assert rules.as_posix().encode()in b
        if key=='src/environment.rs':
            marker=b'pub fn roster_identity('
            assert b.count(marker)==1
            b=b.replace(marker,b'''pub fn data2_hand(&self)->Option<Vec<u32>>{
                self.rm.combat.as_ref().map(|s|s.player.hand.iter().map(|v|v.get()).collect())
            }
            '''+marker)
        put_checked(src/key,b)
    args=base['args'];args[-1]=str(src/'Cargo.toml');tool=Path(args[0]).parent
    assert '--offline'in args and '--locked'in args
    env=dict(os.environ,PATH=str(tool)+os.pathsep+os.environ['PATH'],CARGO_TARGET_DIR=str(BUILD/'target'),
        CARGO_HOME=str(BUILD/'cargo-home'),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(tool.parent.rglob('*gcc.exe'))))
    p=BUILD/f'compile{time.time_ns()}.log'
    with p.open('xb')as fp:r=subprocess.run(args,cwd=BUILD,env=env,stdout=fp,stderr=-2)
    if r.returncode:
        print(p.read_text(errors='replace')[-1500:]);r.check_returncode()
    put(EXE,(BUILD/'target/release/rep22_act2_1.exe').read_bytes())
    publish(BUILD/'lock.json',dict(sha=digest(EXE),before=before,after=after,source=digest(E/'hands2.rs'),
        args=args,driver=digest(src/'src/environment.rs'),seconds=elapsed()-started,template=digest(ORIG/'input.json')))
    print(round(elapsed()-started,3),physical(BUILD),stamp())
def check(v,response):
    assert response['end']==v['hp_T']
    cuts=v['cuts'];out=[];counts=Counter()
    for step,views,hand,flags,num in response['steps']:
        assert num>=sum(bool(f&2)for f in flags)
        for n,b in enumerate(views):
            c=cuts[len(out)]
            assert c['step']==step and c['state']==b
            if c['d'] is None:out.append(None);continue
            assert n==len(views)-1 and c['d']==step+1 and hand==v['states'][step+1][0]['hand']
            assert len(hand)==len(flags) and all(0<=t<=7 and t&5!=5 for t in flags)
            out.append([num,flags])
            counts['hands']+=1;counts['draw_events']+=num
            for f in flags:counts[library2.provenance(f)]+=1
    assert len(out)==len(cuts)
    return out,counts
def init():
    global pipe,cache,plan,lock
    pipe=Pipe(EXE);cache={};plan=read(W/'plan.json')['plan']
    lock=digest(BUILD/'lock.json')
    Finalize(None,pipe.close,exitpriority=32)
def annotate(folder):
    tag,num=folder.name[1:].rsplit('_',1)
    name=read(W/'runs'/tag/'open.json')['spec']['source']
    if name not in cache:cache[name]=Inputs(name+'.json')
    db=cache[name]
    cost=read(folder/'receipt.gz')
    tasks=[(i,db[i])for i,_ in cost['assigned']]
    lookup={t['id']:t for i,t in tasks}
    rows={};counts=Counter()
    for item in library2.index(folder,plan):
        v=library2.pull(folder,item,plan,False)
        t=lookup[v['parent']['id']]
        assert t['occurrence']==v['entry']and t['donor']==v['ancestor']
        r=pipe(seed=t['seed'],prefix=t['prefix'],actions=v['actions'])
        flags,cnt=check(v,r)
        rows[v['battle']]=[v['proof'],flags,sig(r)];counts.update(cnt)
    z=dict(seal=digest(folder/'seal.json'),observer=lock,results=rows,counts=counts)
    f=W/'hands'/(folder.name+'.gz')
    publish(f,z)
    assert sig(read(f))==sig(z)
    return [folder.name,digest(f),counts,len(rows)]
def extend(n='4',limit='0',minimum='1500'):
    n=int(n);limit=int(limit);floor=int(minimum)
    assert 1<=n<=9 and digest(EXE)==read(BUILD/'lock.json')['sha']
    guard(180_000_000,floor)
    tic=elapsed();counts=Counter();total=0
    remaining=[p for p in sorted((W/'shards').glob('s*'))if not(W/'hands'/(p.name+'.gz')).exists()]
    if limit:
        import random
        remaining=random.Random(723).sample(remaining,min(limit,len(remaining)))
    with ProcessPoolExecutor(n,initializer=init)as pool:
        for j in range(0,len(remaining),n*3):
            if left()<floor+60:break
            guard(120_000_000,floor)
            for name,sha256,c,v in pool.map(annotate,remaining[j:j+3*n]):
                counts.update(c);total+=v
            if j%(n*15)==0:print(j,total,round(elapsed()-tic,3),flush=True)
    info=dict(seconds=elapsed()-tic,workers=n,battles=total,counts=counts,cpu=cpu(),stamp=stamp())
    publish(W/'hand-runs'/f'{time.time_ns()}.json',info)
    print(info,flush=True)
def run(mode,*args):
    if mode=='build':build()
    elif mode=='extend':extend(*args)
    else:raise ValueError(mode)
