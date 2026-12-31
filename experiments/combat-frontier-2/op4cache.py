"""Independent OP4 solver build. Only memo layouts and eviction differ."""
from a1price import *
from instrument import build
import inspect
def location(version):return W/f'packed{version}.exe'
def make():
    raw=R/'experiments/combat-optimal-4/kernel.rs'
    for n in [8,16,24]:
        tag='k'+str(n)
        base=op.K/f'build/{tag}.rs'
        s=raw.read_text('utf8').replace('N:usize=8','N:usize='+str(n))
        assert base.read_text('utf8')==s
        edits=[('pre:HashMap<(u8,G,B),V>','pre:Cache'),('pre:HashMap::default()', 'pre:Cache::default()'),
           ('if let Some(&z)=self.pre.get(', 'if let Some(z)=self.pre.fetch('),
           ('self.opts.entry((g,e,d))','if self.opts.len()>=100000{self.opts.clear()}\n        self.opts.entry((g,e,d))'),
           ('o.word));Rc::new(r)','o.word));r.shrink_to_fit();Rc::new(r)')]
        for x,y in edits:
            assert s.count(x)==1,x
            s=s.replace(x,y)
        p=W/f'packed{tag}.rs'
        s+='\n'+(E/'arena.rs').read_text('utf8')
        if not p.exists():p.write_text(s,'utf8')
        assert p.read_text('utf8')==s
        if not location(tag).exists():build('packed'+tag,p)
class Packed(op.DP):
    def __init__(self,label):
        self.p=subprocess.Popen([location(label)],stdin=-1,stdout=-1)
def test():
    out=[]
    # Sample only already queried states, including both targets and every
    # preexisting action in each public menu. Vary width and lack of closure.
    for i,a,t in [(7,0,6),(8,4,7),(7,22,6),(7,10,7),(7,1,13),(8,22,7)]:
        data=orjson.loads(gzip.open(W/f'duoreal-{i}-{a}.gz').read())
        for tag in (['k8','k16','k24']if not a else ['k16','k24']):
            num=0;count=0
            with closing(op.DP(tag))as orig,closing(Packed(tag))as packed:
                for x in data[:3]:
                    for arm in x['rows']:
                        for off,k,(g,h,b,e,d),w,*_ in arm['log']:
                            args=(int(num==0),a,t if num==0 else max(1,t-k),g,b,h,e,d,True)
                            left,right=orig.call(*args),packed.call(*args)
                            assert left[:5]==right[:5]and left[6:]==right[6:]
                            num+=1;count+=len(left[6])
                out.append(dict(i=i,a=a,t=t,tag=tag,states=num,actions=count,reference=digest(op.K/f'build/{tag}/dp.exe'),packed=digest(location(tag))))
                print(i,a,t,tag,num,count,flush=True)
    save(D/'CACHE-CHECK.csv',out)
    lock('LOCK-CACHE',dict(description='MEMORY.md. OP4 re-encoding only, same queries and comparison. Original and memory-limited readers checked on the union of each reachable full menu in CACHE-CHECK.csv. Performance unrelated to the actors.'),
        [D/'CACHE-CHECK.csv',D/'MEMORY.md',D/'LOCK-PRICE.json',*[location(k)for k in ('k8','k16','k24')],*[W/f'packed{k}.rs'for k in ('k8','k16','k24')]])
def packed_label(i,a):
    code=inspect.getsource(label)
    for x,y in [('def label(', 'def packed_run('),
       ("assert proof['sha256'][exe.relative_to(R.parent).as_posix()]==digest(exe)",
        """assert proof['sha256'][exe.relative_to(R.parent).as_posix()]==digest(exe)
    exe=location(version)
    assert read(D/'LOCK-CACHE.json')['sha256'][exe.relative_to(R.parent).as_posix()]==digest(exe)"""),
       ('closing(op.DP(version))','closing(Packed(version))'),
       ('assert ram()>4e9 and peak(oracle.p)<5.5e9','assert ram()>4e9 and peak(oracle.p)<5.5e9,(ram(),peak(oracle.p),i,a,num)'),
       ('elapsed=time.perf_counter()-stamp,inputs=pids','elapsed=time.perf_counter()-stamp,memo="arena",inputs=pids')]:
        assert code.count(x)==1,x
        code=code.replace(x,y)
    env=dict(globals())
    exec(code,env)
    env['packed_run'](i,a)
def launch(lane,other):
    env=dict(globals())
    src=inspect.getsource(run)
    if other:
        src=src.replace("    stop=datetime.", "    queues=[c for c in queues if c!=[7,19]]\n    stop=datetime.")
    exec(src,env)
    env['run'](lane)
if __name__=='__main__':
    if sys.argv[1]=='build':
        make();test()
    elif sys.argv[1]=='label':packed_label(*map(int,sys.argv[2:]))
    else:launch(int(sys.argv[1]),len(sys.argv)>2)
